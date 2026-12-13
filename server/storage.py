"""Private image persistence across S3 and persistent local volumes."""

import os

try:
    from . import settings
except ImportError:
    import settings


def s3():
    import boto3

    return boto3.client(
        "s3",
        endpoint_url=os.environ.get("TALLY_S3_ENDPOINT") or None,
        region_name=os.environ.get("TALLY_S3_REGION", "auto"),
        aws_access_key_id=os.environ.get("TALLY_S3_ACCESS_KEY"),
        aws_secret_access_key=os.environ.get("TALLY_S3_SECRET_KEY"),
    )


def store_image(user, h, b, mime):
    bucket = os.environ.get("TALLY_S3_BUCKET", "")
    if bucket:
        s3().put_object(
            Bucket=bucket,
            Key=f"shops/{user}/images/{h}",
            Body=b,
            ContentType=mime,
            CacheControl="private, max-age=86400, immutable",
            Metadata={"sha256": h},
        )
    else:
        p = settings.DATA / "images" / user / h
        p.parent.mkdir(parents=True, exist_ok=True)
        if not p.exists():
            p.write_bytes(b)


def load_image(user, h):
    bucket = os.environ.get("TALLY_S3_BUCKET", "")
    if bucket:
        o = s3().get_object(Bucket=bucket, Key=f"shops/{user}/images/{h}")
        return o["Body"].read(), o.get("ContentType", "image/jpeg")
    p = settings.DATA / "images" / user / h
    if not p.is_file():
        return None, None
    b = p.read_bytes()
    m = (
        "image/jpeg"
        if b.startswith(b"\xff\xd8")
        else "image/png"
        if b.startswith(b"\x89PNG\r\n\x1a\n")
        else "image/webp"
    )
    return b, m


def delete_images(user):
    bucket = os.environ.get("TALLY_S3_BUCKET", "")
    if bucket:
        client = s3()
        prefix = f"shops/{user}/images/"
        token = None
        while True:
            args = {"Bucket": bucket, "Prefix": prefix}
            if token:
                args["ContinuationToken"] = token
            page = client.list_objects_v2(**args)
            keys = [{"Key": x["Key"]} for x in page.get("Contents", [])]
            if keys and client.delete_objects(
                Bucket=bucket, Delete={"Objects": keys, "Quiet": True}
            ).get("Errors"):
                raise RuntimeError("Image deletion failed")
            if not page.get("IsTruncated"):
                break
            token = page.get("NextContinuationToken")
    else:
        import shutil

        folder = settings.DATA / "images" / user
        if folder.exists():
            shutil.rmtree(folder)
