"""Private dataset file storage with a local development fallback."""

from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
from urllib.parse import quote

import requests
from django.conf import settings


STORAGE_PREFIX = "supabase://"


def _remote_configured():
    return bool(
        getattr(settings, "SUPABASE_URL", "")
        and getattr(settings, "SUPABASE_STORAGE_SERVICE_KEY", "")
    )


def _object_url(bucket, object_path):
    base_url = settings.SUPABASE_URL.rstrip("/")
    return f"{base_url}/storage/v1/object/{quote(bucket, safe='')}/{quote(object_path, safe='/')}"


def store_dataset(uploaded_file, object_path, local_path):
    """Persist an uploaded CSV remotely when configured, otherwise locally."""
    if _remote_configured():
        bucket = settings.SUPABASE_STORAGE_BUCKET
        response = requests.post(
            _object_url(bucket, object_path),
            data=uploaded_file.read(),
            headers={
                "Authorization": f"Bearer {settings.SUPABASE_STORAGE_SERVICE_KEY}",
                "apikey": settings.SUPABASE_STORAGE_SERVICE_KEY,
                "Content-Type": "text/csv",
                "x-upsert": "false",
            },
            timeout=60,
        )
        response.raise_for_status()
        return f"{STORAGE_PREFIX}{bucket}/{object_path}"

    Path(local_path).parent.mkdir(parents=True, exist_ok=True)
    with open(local_path, "wb") as destination:
        for chunk in uploaded_file.chunks():
            destination.write(chunk)
    return str(local_path)


def delete_dataset_file(file_path):
    """Delete a stored dataset object or a legacy/local file."""
    if file_path.startswith(STORAGE_PREFIX) and _remote_configured():
        bucket, _, object_path = file_path[len(STORAGE_PREFIX):].partition("/")
        if not bucket or not object_path:
            return
        response = requests.delete(
            _object_url(bucket, object_path),
            headers={
                "Authorization": f"Bearer {settings.SUPABASE_STORAGE_SERVICE_KEY}",
                "apikey": settings.SUPABASE_STORAGE_SERVICE_KEY,
            },
            timeout=30,
        )
        response.raise_for_status()
        return

    try:
        os.remove(file_path)
    except FileNotFoundError:
        pass


@contextmanager
def dataset_local_path(file_path):
    """Yield a local CSV path, downloading private objects to a temporary file."""
    if not file_path.startswith(STORAGE_PREFIX):
        if not Path(file_path).is_file():
            raise FileNotFoundError(f"Dataset file not found: {file_path}")
        yield file_path
        return

    if not _remote_configured():
        raise RuntimeError("Supabase Storage is required to read this dataset.")

    bucket, _, object_path = file_path[len(STORAGE_PREFIX):].partition("/")
    response = requests.get(
        _object_url(bucket, object_path),
        headers={
            "Authorization": f"Bearer {settings.SUPABASE_STORAGE_SERVICE_KEY}",
            "apikey": settings.SUPABASE_STORAGE_SERVICE_KEY,
        },
        timeout=60,
    )
    response.raise_for_status()
    temporary = tempfile.NamedTemporaryFile(suffix=".csv", delete=False)
    try:
        temporary.write(response.content)
        temporary.close()
        yield temporary.name
    finally:
        temporary.close()
        os.remove(temporary.name)
