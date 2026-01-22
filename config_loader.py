from pathlib import Path
# Pathlib is used for all file and directory handling.
import yaml
#yaml is used to loading configratino file writen in yaml
#YAML allows to keep bussiness logics outside the code

project_root = Path(__file__).resolve().parent
#__file__ built in python variable that contain current file path
# .parent Returns the directory containing the current file
config_dir = project_root / "config"

auth_path = config_dir / "auth.yaml"
filters_path = config_dir / "filters.yaml"

def load_yaml(path: Path) -> dict:
    # Ensure the configuration file exists before attempting to read it
    if not path.exists():
        raise FileNotFoundError(f"Config file not found: {path}")

    # Open and safely parse the YAML file into a Python dictionary
    # `safe_load` is used to avoid executing arbitrary code from YAML
    with path.open("r", encoding="utf-8") as file:
        data = yaml.safe_load(file)

    # Treat empty or invalid YAML as an error to avoid silent failures
    if data is None:
        raise ValueError(f"YAML file is empty or invalid: {path}")

    return data



def load_auth_config() -> dict:
    # Load and parse the authentication YAML file
    data = load_yaml(auth_path)

    # Validate that the expected top-level 'apollo' key exists
    # This ensures required authentication settings are present
    if "apollo" not in data:
        raise ValueError("apollo not found in auth config")

    # Return only the Apollo-specific auth configuration
    # (e.g. API base URL and environment variable name)
    return data["apollo"]



def load_filter_config() -> dict:
    # Load and parse the filters YAML file
    data = load_yaml(filters_path)

    # Validate that the expected top-level 'filters' key exists
    # This ensures all search and segmentation rules are defined
    if "filters" not in data:
        raise ValueError("filters not found in filters config")

    # Return only the filters section used by the application
    # (e.g. titles, regions, location groupings)
    return data["filters"]
