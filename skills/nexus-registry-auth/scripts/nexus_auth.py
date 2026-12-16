#!/usr/bin/env python3
"""Verify read-only Nexus and OCI access with local credentials."""

import argparse
import base64
import hashlib
import json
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


def image_path(value):
    repository, separator, digest = value.partition("@")
    if not separator or not DIGEST.fullmatch(digest) or not all(
            REPOSITORY.fullmatch(part) for part in repository.split("/")):
        raise ProbeError("Supply a registry-relative image path pinned to a SHA-256 digest.")
    return f"/v2/{repository}/manifests/{digest}", digest


def credentials(path):
    if not stat.S_ISREG(path.stat().st_mode):
        raise ProbeError("The local credential file must be a regular file.")
    with path.open("rb") as stream:
        raw = stream.read(MAX_SECRETS_BYTES + 1)
    if len(raw) > MAX_SECRETS_BYTES:
        raise ProbeError("The local credential file exceeds the size limit.")
    fields = {}
    for line in raw.decode("utf-8").splitlines():
        if not line.strip() or line.lstrip().startswith("#"):
            continue
        key, sep, value = line.partition("=")
        key, value = key.strip(), value.strip()
        if not sep or key not in ("username", "password") or key in fields or not value:
            raise ProbeError("Expected one username and one password assignment.")
        if value[0] in ("'", '"'):
            if len(value) < 2 or value[-1] != value[0]:
                raise ProbeError("Credential quoting is incomplete.")
            value = value[1:-1]
        if not value or any(ord(c) < 32 or ord(c) == 127 for c in value):
            raise ProbeError("Credential values must be nonempty and free of control characters.")
        fields[key] = value
    if fields.keys() != {"username", "password"} or ":" in fields["username"]:
        raise ProbeError("Expected a valid username and password.")
    pair = f"{fields['username']}:{fields['password']}".encode("utf-8")
    return "Basic " + base64.b64encode(pair).decode("ascii")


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
        authorization = credentials(args.secrets_file)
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
