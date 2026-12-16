"""UTF-8 YAML configuration with nested attribute access."""

import yaml


def load_config(config_path):
    with open(config_path, "r", encoding="utf-8") as file:
        cfg = yaml.safe_load(file)
    if not isinstance(cfg, dict):
        raise ValueError("expected a YAML mapping")
    return Config(cfg)


class Config(dict):
    def __getattr__(self, key):
        try:
            item = self[key]
        except KeyError as exc:
            raise AttributeError(key) from exc

        if isinstance(item, dict) and not isinstance(item, Config):
            item = Config(item)
            self[key] = item

        return item
