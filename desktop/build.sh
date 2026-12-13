#!/bin/bash
set -eu
cd "$(dirname "$0")"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
for lib in kernel32 shell32 user32; do
    case $lib in
        kernel32) functions="GetModuleFileNameW GetPrivateProfileStringW ExitProcess";;
        shell32) functions="ShellExecuteW";;
        user32) functions="MessageBoxW";;
    esac
    echo "LIBRARY $lib.dll" > "$tmp/$lib.def"
    echo EXPORTS >> "$tmp/$lib.def"
    for func in $functions; do echo "$func" >> "$tmp/$lib.def"; done
    ld -m i386pep -shared --out-implib "$tmp/lib$lib.a" -o "$tmp/$lib.dll" "$tmp/$lib.def" 2>/dev/null || test -f "$tmp/lib$lib.a"
done
gcc -m64 -mabi=ms -mno-red-zone -O1 -fpie -fno-zero-initialized-in-bss -fshort-wchar -fno-asynchronous-unwind-tables -fno-stack-protector -ffreestanding -fno-ident -S Launcher.c -o "$tmp/app.s"
sed -i '/\.section[[:blank:]]*\.note/d;s/\.section[[:blank:]]*\.rodata.*/.section .rdata,"a"/;s/\.type\|\.size/.ignoredmarker/' "$tmp/app.s"
sed -i '/ignoredmarker/d' "$tmp/app.s"
python3 coff.py "$tmp/app.s" "$tmp/win.o"
ld -m i386pep --image-base 0x400000 --subsystem windows --entry start -o Tallymint.exe "$tmp/win.o" -L"$tmp" -lkernel32 -lshell32 -luser32
