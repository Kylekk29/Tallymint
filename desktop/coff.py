"""Compile x86-64 Windows assembly with the LLVM COFF backend."""
from ctypes import CDLL, c_void_p as P, c_char_p as S, c_int as I, c_size_t as Z, POINTER, byref
import sys
lib=CDLL('libLLVM-19.so')
def api(name,rest,*args):
 f=getattr(lib,'LLVM'+name); f.restype=rest; f.argtypes=args
 return f
for suffix in ['TargetInfo','Target','TargetMC','AsmPrinter','AsmParser']:
 api('InitializeX86'+suffix,None)()
triple=b'x86_64-pc-windows-msvc'
ctx=api('ContextCreate',P)()
mod=api('ModuleCreateWithNameInContext',P,S,P)(b'launcher',ctx)
api('SetTarget',None,P,S)(mod,triple)
src=open(sys.argv[1],'rb').read().replace(b'.rdata,"a"',b'.rdata,"dr"')
api('SetModuleInlineAsm2',None,P,S,Z)(mod,src,len(src))
target=P();err=S()
if api('GetTargetFromTriple',I,S,POINTER(P),POINTER(S))(triple,byref(target),byref(err)):raise Exception(err.value)
machine=api('CreateTargetMachine',P,P,S,S,S,I,I,I)(target,triple,b'generic',b'',2,0,0)
if api('TargetMachineEmitToFile',I,P,P,S,I,POINTER(S))(machine,mod,sys.argv[2].encode(),1,byref(err)):raise Exception(err.value)

