"""Validate ALAM design files offline. Optionally pass the Postman v2.1 schema path."""
import argparse
import json
import re
from pathlib import Path

import jsonschema
import yaml
from openapi_spec_validator import validate

DOCS = Path(__file__).resolve().parents[1]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load(filename):
    return (DOCS / filename).read_text()


def validate_sample(spec, schema, value):
    validator = jsonschema.Draft202012Validator
    validator({"components": spec["components"], **schema},
              format_checker=validator.FORMAT_CHECKER).validate(value)


def check_requests(spec, collection):
    ops = {op["operationId"]: (path, method, op)
           for path, methods in spec["paths"].items() for method, op in methods.items()}
    seen = set()
    count = 0
    for folder in collection["item"]:
        for item in folder["item"]:
            name = item["name"].split()[0]
            require(name not in seen, f"Repeated request {name}")
            seen.add(name)
            path, method, op = ops[name]
            req = item["request"]
            url = req["url"]["raw"].split("?")[0].removeprefix("{{baseUrl}}")
            require(req["method"].lower() == method, f"Wrong method for {name}")
            require(re.sub(r"{{\w+}}", "{}", url) == re.sub(r"{\w+}", "{}", path),
                    f"Wrong path for {name}")
            require(op["x-permissions"] and op["x-roles"], f"Missing policy for {name}")
            require(("body" in req) == ("requestBody" in op), f"Body mismatch for {name}")
            for param in op.get("parameters", []):
                if "example" in param:
                    validate_sample(spec, param["schema"], param["example"])
            if "body" in req:
                schema = op["requestBody"]["content"]["application/json"]["schema"]
                model = spec["components"]["schemas"][schema["$ref"].split("/")[-1]]
                for example in model["examples"]:
                    validate_sample(spec, schema, example)
                body = json.loads(req["body"]["raw"].replace("{{otp}}", "123456"))
                validate_sample(spec, schema, body)
                count += 1
    require(set(ops) == seen, "Collection is missing operations")
    planned = set(re.findall(r"OPS-\d+", load("DEVELOPMENT_PLAN.md")))
    stages = {op["x-stage"] for _, _, op in ops.values()}
    require(planned == {s for s in stages if s.startswith("OPS-")}, "OPS coverage mismatch")
    print(f"Validated {len(ops)} operations and {count} request bodies")


def check_docs(spec):
    guide = load("API_DOCUMENTATION.md")
    examples = [json.loads(text[text.index("{"):])
                for text in re.findall(r"```(?:http|json)\n(.*?)```", guide, re.S)
                if "{" in text]
    models = ("Error Health Login Access NewNode Node ProbeResult CatalogEntry "
              "Launch Job Job Audit Launch").split()
    require(len(examples) == len(models), "Update the API guide example mapping")
    for name, value in zip(models, examples):
        validate_sample(spec, {"$ref": "#/components/schemas/" + name}, value)
    for code in spec["components"]["schemas"]["ErrorCode"]["enum"]:
        require(f"`{code}`" in load("API_ERROR_CODES.md"), f"Missing error {code}")
    routes = re.findall(r"\| (GET|POST|PATCH|DELETE|PATCH/DELETE) \| `/api/v1(/[^`]+)`", guide)
    for methods, path in routes:
        for method in methods.split("/"):
            require(method.lower() in spec["paths"][path], f"Missing {method} {path}")
    for page in [*DOCS.glob("API*.md"), DOCS / "WEBSOCKET_EVENTS.md"]:
        for link in re.findall(r"\]\(([^)#]+)", page.read_text()):
            if "://" not in link:
                require((page.parent / link).exists(), f"Broken link {link}")
    print(f"Validated {len(examples)} guide examples, error codes, routes and links")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("postman_schema", nargs="?", type=Path)
    args = parser.parse_args()
    spec = yaml.safe_load(load("OPENAPI.yaml"))
    validate(spec)
    collection = json.loads(load("POSTMAN_COLLECTION.json"))
    if args.postman_schema:
        schema = json.loads(args.postman_schema.read_text())
        jsonschema.Draft4Validator(schema).validate(collection)
        print("Validated Postman v2.1 format")
    check_requests(spec, collection)
    check_docs(spec)
