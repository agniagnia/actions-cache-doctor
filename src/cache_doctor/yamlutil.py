"""YAML helpers that preserve GitHub Actions' `on` key as a string."""
from __future__ import annotations

import yaml


class WorkflowLoader(yaml.SafeLoader):
    pass


# PyYAML's YAML 1.1 resolver treats `on` and `off` as booleans. GitHub Actions
# uses `on` as a mapping key, so keep it as a string while retaining true/false.
WorkflowLoader.yaml_implicit_resolvers = {
    key: [(tag, regexp) for tag, regexp in resolvers if tag != "tag:yaml.org,2002:bool"]
    for key, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}
WorkflowLoader.add_implicit_resolver(
    "tag:yaml.org,2002:bool",
    yaml.SafeLoader.yaml_implicit_resolvers["t"][0][1],
    list("tTfF"),
)


def load_workflow(text: str) -> object:
    return yaml.load(text, Loader=WorkflowLoader)
