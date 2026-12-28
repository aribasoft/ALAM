"""Build the REST indexes and Postman 2.1 collection from docs/OPENAPI.yaml.

Run with --check to compare checked-in artifacts without writing files.
Requires PyYAML. No network access or application credentials are needed.
"""
import argparse
import json
import re
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = yaml.safe_load((ROOT / "OPENAPI.yaml").read_text())
BASE = SPEC["servers"][0]["url"]
SCHEMAS = SPEC["components"]["schemas"]
COLLECTION = {
    "info": {
        "name": "ALAM v1 · Planned REST API",
        "description": "Use one request at a time on a disposable HTTPS lab. See API_SECURITY.md. Set local variables only. Never run all folders as a batch.",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "item": [],
}
VARIABLES = {"baseUrl": BASE}
FOLDERS = {}


def variable(name, default=""):
    VARIABLES.setdefault(name, default)
    return "{{" + name + "}}"


def request_for(path, method, op):
    url = "{{baseUrl}}" + path
    headers = [{"key": "Accept", "value": "application/json"}]
    query = []
    for param in op.get("parameters", []):
        key = param["name"]
        sample = param.get("example", "")
        if param["in"] == "path":
            kind = path.split("{" + key + "}")[0].strip("/").split("/")[-1]
            name = kind.replace("-", "_") + "_" + key
            url = url.replace("{" + key + "}", variable(name, sample))
        elif param["in"] == "query":
            query.append({"key": key, "value": str(sample), "disabled": not param["required"]})
        elif key == "Idempotency-Key":
            headers.append({"key": key, "value": "{{$guid}}"})
    auth = op["security"][0] if op["security"] else {}
    if "CsrfHeader" in auth:
        headers.append({"key": "X-CSRFToken", "value": variable("csrfToken")})
    req = {
        "method": method.upper(),
        "header": headers,
        "auth": {"type": "noauth"},
        "description": " · ".join([op["x-stage"], op["x-permissions"], op.get("description", "")]).rstrip(" ·"),
    }
    if "Bearer" in auth:
        req["auth"] = {"type": "bearer", "bearer": [{"key": "token", "value": variable("accessToken"), "type": "string"}]}
    if "requestBody" in op:
        headers.append({"key": "Content-Type", "value": "application/json"})
        schema = op["requestBody"]["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
        example = SCHEMAS[schema]["examples"][0]
        raw = json.dumps(example, indent=2)
        for name in ("password", "current_password", "new_password", "otp", "private_key", "code", "token"):
            if '"' + name + '":' in raw:
                raw = re.sub('("' + name + '": )"[^"]+"', r'\1"' + variable(name) + '"', raw)
        req["body"] = {"mode": "raw", "raw": raw, "options": {"raw": {"language": "json"}}}
    enabled = [p["key"] + "=" + p["value"] for p in query if not p["disabled"]]
    req["url"] = {
        "raw": url + ("?" + "&".join(enabled) if enabled else ""),
        "host": ["{{baseUrl}}"],
        "path": url.split("/")[1:],
        "query": query,
    }
    return req


def artifacts():
    endpoints = ["# REST endpoint matrix", "",
                 "M1–M3 implemented locally. Later stages planned. Paths are relative to `/api/v1`. OPS and Future items follow M7. A dash means no JSON body. See [errors](API_ERROR_CODES.md) and [permissions](API_PERMISSION_MATRIX.md).", "",
                 "| Stage | Method and path | Operation | Request | Success |",
                 "|---|---|---|---|---|"]
    permissions = ["# REST permission matrix", "",
                   "M1–M3 implemented locally. Later stages planned. Roles are default eligibility. Require every grant joined by + and apply [resource restrictions](API_SECURITY.md) on every call. A granted Operator has an explicit terminal grant. An auditor Viewer needs the audit variant. An independent Admin cannot be the job creator. See [socket controls](WEBSOCKET_EVENTS.md).", "",
                   "| Method and path | Required grants or authentication | Eligible roles | Additional conditions |",
                   "|---|---|---|---|"]
    seen = set()
    for path, methods in SPEC["paths"].items():
        for method, op in methods.items():
            name = op["operationId"]
            if name in seen:
                raise ValueError(name)
            seen.add(name)
            tag = op["tags"][0]
            folder = FOLDERS.setdefault(tag, {"name": tag, "item": []})
            folder["item"].append({"name": name + " · " + op["summary"], "request": request_for(path, method, op)})
            route = f"`{method.upper()} {path}`"
            code, response = next((k, v) for k, v in op["responses"].items() if k.startswith("2"))
            def schema_name(item):
                if "content" not in item:
                    return "—"
                return item["content"]["application/json"]["schema"]["$ref"].split("/")[-1]
            body = schema_name(op.get("requestBody", {}))
            endpoints.append(f'| {op["x-stage"]} | {route} | {op["summary"]} | {body} | {code} {schema_name(response)} |')
            permissions.append(f'| {route} | `{op["x-permissions"]}` | {op["x-roles"]} | {op.get("description", "—")} |')
    COLLECTION["item"] = list(FOLDERS.values())
    COLLECTION["variable"] = [{"key": k, "value": v} for k, v in VARIABLES.items()]
    note = "\n\nGenerated from [OPENAPI.yaml](OPENAPI.yaml) with `python docs/tools/render_api.py`.\n"
    return {
        "API_ENDPOINT_MATRIX.md": "\n".join(endpoints) + note,
        "API_PERMISSION_MATRIX.md": "\n".join(permissions) + note,
        "POSTMAN_COLLECTION.json": json.dumps(COLLECTION, ensure_ascii=False, indent=2) + "\n",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    check = parser.parse_args().check
    for filename, content in artifacts().items():
        path = ROOT / filename
        if check:
            if not path.exists() or path.read_text() != content:
                raise SystemExit(f"Outdated API artifact: {filename}")
        else:
            path.write_text(content)
