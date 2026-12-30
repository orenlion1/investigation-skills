#!/usr/bin/env python3
"""Verify read-only Nexus and OCI access with local credentials."""

import argparse
import base64
import hashlib
import json
import os
import re
import stat
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlsplit, urlunsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener


MAX_RESPONSE_BYTES = 4 * 1024 * 1024
MAX_SECRETS_BYTES = 16 * 1024
REPOSITORY = re.compile(r"[a-z0-9]+(?:[._-]+[a-z0-9]+)*")
DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
MANIFEST_TYPES = ", ".join((
    "application/vnd.oci.image.manifest.v1+json",
    "application/vnd.oci.image.index.v1+json",
    "application/vnd.docker.distribution.manifest.v2+json",
    "application/vnd.docker.distribution.manifest.list.v2+json",
))


class ProbeError(Exception):
    """A fixed, safe-to-display error."""


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def origin(value):
    url = urlsplit(value)
    if (url.scheme != "https" or not url.hostname or url.username is not None
            or url.password is not None or url.path not in ("", "/")
            or url.query or url.fragment or url.netloc.endswith(":")
            or not re.fullmatch(r"[A-Za-z0-9.\[\]:-]+", url.netloc)):
        raise ProbeError("A probe URL must be an HTTPS origin without credentials.")
    if url.port is not None and not 1 <= url.port <= 65535:
        raise ProbeError("Invalid HTTPS origin port.")
    return urlunsplit(("https", url.netloc, "", "", ""))


def endpoint_key(value):
    """Identify an origin by host and port, so letter case and an explicit :443 do not matter."""
    url = urlsplit(origin(value))
    return url.hostname, url.port or 443


def image_path(value):
    repository, separator, digest = value.partition("@")
    if not separator or not DIGEST.fullmatch(digest) or not all(
            REPOSITORY.fullmatch(part) for part in repository.split("/")):
        raise ProbeError("Supply a registry-relative image path pinned to a SHA-256 digest.")
    return f"/v2/{repository}/manifests/{digest}", digest


def local_entry(directory, name, *, folder):
    """Select an existing entry of the requested type before opening it."""
    with os.scandir(directory) as entries:
        for entry in entries:
            if entry.name == name:
                matches = entry.is_dir if folder else entry.is_file
                if matches(follow_symlinks=False):
                    return entry.name
                break
    raise ProbeError("Expected a local credential file in a directory without symlinks.")


def open_local_file(path):
    """Open each component relative to its verified parent, without following links."""
    if path.is_absolute():
        path = path.relative_to(Path.cwd())
    if not path.parts or ".." in path.parts:
        raise ProbeError("Select a credential file within the working directory.")
    if (os.open not in os.supports_dir_fd or os.scandir not in os.supports_fd
            or not hasattr(os, "O_NOFOLLOW")):
        raise ProbeError("This platform cannot safely open local credential files.")
    directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
    directory = os.open(".", directory_flags)
    try:
        for part in path.parts[:-1]:
            name = local_entry(directory, part, folder=True)
            child = os.open(name, directory_flags, dir_fd=directory)
            os.close(directory)
            directory = child
        name = local_entry(directory, path.name, folder=False)
        return os.open(name, os.O_RDONLY | os.O_NONBLOCK | os.O_NOFOLLOW, dir_fd=directory)
    finally:
        os.close(directory)


def read_private(path):
    """Check and read one open file, so it cannot be swapped between the two steps."""
    descriptor = open_local_file(path)
    with os.fdopen(descriptor, "rb") as stream:
        status = os.fstat(stream.fileno())
        if not stat.S_ISREG(status.st_mode):
            raise ProbeError("The local credential file must be a regular file.")
        if hasattr(os, "getuid") and (status.st_uid != os.getuid() or status.st_mode & 0o077):
            raise ProbeError("Other users can reach the local credential file. "
                             "Own it and run chmod 600 on it.")
        return stream.read(MAX_SECRETS_BYTES + 1)


def credentials(path):
    """Return the Authorization header and the only origins that may receive it."""
    raw = read_private(path)
    if len(raw) > MAX_SECRETS_BYTES:
        raise ProbeError("The local credential file exceeds the size limit.")
    fields, approved = {}, set()
    for line in raw.decode("utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or key not in ("username", "password", "url") or key in fields or not value:
            raise ProbeError("Expected one username, one password and at least one url assignment.")
        if value[0] in ("'", '"'):
            if len(value) < 2 or value[-1] != value[0]:
                raise ProbeError("Credential quoting is incomplete.")
            value = value[1:-1]
        if not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ProbeError("Credential values must be nonempty and free of control characters.")
        if key == "url":
            approved.add(endpoint_key(value))
        else:
            fields[key] = value
    if fields.keys() != {"username", "password"} or ":" in fields["username"]:
        raise ProbeError("Expected a valid username and password.")
    if not approved:
        raise ProbeError("The local credential file approves no origin. "
                         "The user must add a url= line for each Nexus and Docker origin.")
    pair = f"{fields['username']}:{fields['password']}".encode("utf-8")
    return "Basic " + base64.b64encode(pair).decode("ascii"), approved


def request(opener, url, accept, authorization=None):
    headers = {"Accept": accept}
    if authorization:
        headers["Authorization"] = authorization
    try:
        with opener.open(Request(url, headers=headers), timeout=15) as response:
            body = response.read(MAX_RESPONSE_BYTES + 1)
            if len(body) > MAX_RESPONSE_BYTES:
                raise ProbeError("The probe response exceeded the size limit.")
            return response.status, body
    except HTTPError as error:
        with error:
            return error.code, b""
    except URLError:
        raise ProbeError("The HTTPS probe could not connect.") from None


def repositories(body):
    payload = json.loads(body)
    if not isinstance(payload, list) or any(
            not isinstance(item, dict) or not isinstance(item.get("name"), str)
            or not isinstance(item.get("format"), str) for item in payload):
        raise ProbeError("The Nexus catalog response has an unexpected shape.")
    return {(item["name"], item["format"]) for item in payload}


def check_catalog(opener, url, authorization):
    endpoint = url + "/service/rest/v1/repositories"
    anonymous, public = request(opener, endpoint, "application/json")
    status, body = request(opener, endpoint, "application/json", authorization)
    result = {"anonymousStatus": anonymous, "credentialedStatus": status, "verified": False}
    if status == 200:
        visible = repositories(body)
        public = repositories(public) if anonymous == 200 else set()
        result.update(repositoryCount=len(visible),
                      dockerRepositoryCount=sum(kind == "docker" for _, kind in visible),
                      verified=anonymous in (200, 401, 403, 404) and bool(visible - public))
    return result


def check_manifest(opener, url, path, digest, authorization):
    endpoint = url + path
    anonymous, _ = request(opener, endpoint, MANIFEST_TYPES)
    status, body = request(opener, endpoint, MANIFEST_TYPES, authorization)
    matches = status == 200 and "sha256:" + hashlib.sha256(body).hexdigest() == digest
    return {"anonymousStatus": anonymous, "credentialedStatus": status,
            "digestMatched": matches, "verified": matches and anonymous in (401, 403, 404)}


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--repository-url", required=True)
    parser.add_argument("--secrets-file", type=Path, default=Path(".secrets"))
    parser.add_argument("--registry-url")
    parser.add_argument("--image")
    args = parser.parse_args()
    try:
        nexus = origin(args.repository_url)
        if bool(args.registry_url) != bool(args.image):
            raise ProbeError("Supply the Docker registry origin and image digest together.")
        registry = origin(args.registry_url) if args.registry_url else None
        manifest = image_path(args.image) if registry else None
        authorization, approved = credentials(args.secrets_file)
        if any(endpoint_key(url) not in approved for url in (nexus, registry) if url):
            raise ProbeError("A probe origin is not approved for these credentials. "
                             "Only the user may add its url= line to the credential file.")
        opener = build_opener(NoRedirect())
        result = {"catalog": check_catalog(opener, nexus, authorization)}
        if manifest:
            result["manifest"] = check_manifest(opener, registry, *manifest, authorization)
    except ProbeError as error:
        print(str(error), file=sys.stderr)
        return 2
    except (OSError, ValueError):
        print("The local credential file, probe URL, or response could not be read.", file=sys.stderr)
        return 2
    print(json.dumps(result))
    return 0 if all(probe["verified"] for probe in result.values()) else 1


if __name__ == "__main__":
    sys.exit(main())
