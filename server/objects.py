"""Offline image enumeration shared by quotas and the isolated restore drill."""
import hashlib
from pathlib import Path
import re


def names(user, data, bucket, client):
    if not re.fullmatch(r"[a-z0-9_.-]{3,40}",user):
        raise ValueError("Invalid shop")
    if bucket:
        prefix = f"shops/{user}/images/"
        for page in client.get_paginator("list_objects_v2").paginate(Bucket=bucket,Prefix=prefix):
            for entry in page.get("Contents",[]):
                name = entry["Key"]
                if not name.startswith(prefix) or not re.fullmatch("[a-f0-9]{64}",name[len(prefix):]):
                    raise ValueError("Unexpected image object")
                yield name[len(prefix):]
    else:
        folder = Path(data)/"images"/user
        if folder.is_symlink():
            raise ValueError("Image folder link")
        if folder.exists():
            for path in folder.iterdir():
                if path.is_symlink() or not path.is_file() or not re.fullmatch("[a-f0-9]{64}",path.name):
                    raise ValueError("Unexpected local image")
                yield path.name


def check(raw, name):
    if not 0 < len(raw) <= 12000000 or hashlib.sha256(raw).hexdigest()!=name:
        raise ValueError("Invalid image checksum")


def contents(user, name, data, bucket, client):
    if bucket:
        body = client.get_object(Bucket=bucket,Key=f"shops/{user}/images/{name}")["Body"]
        try:
            raw = body.read(12000001)
        finally:
            body.close()
    else:
        with (Path(data)/"images"/user/name).open("rb") as stream:
            raw = stream.read(12000001)
    check(raw,name)
    return raw
