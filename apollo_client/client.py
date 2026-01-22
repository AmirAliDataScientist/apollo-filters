import os
# Used to read sensitive configuration (API keys) from environment variables.
# This keeps secrets out of source code and configuration files,
# making the project safer and easier to deploy across environments.

import requests
# HTTP client library used to communicate with external APIs.
# All Apollo API interactions are handled through this library,
# providing a simple and reliable way to make authenticated
# POST and GET requests.

from config_loader import load_auth_config
# Imports the centralized authentication configuration loader.


class ApolloClient:
    """
    Lightweight client wrapper for interacting with the Apollo API.
    Keeping all Apollo API interactions in one place makes the
    rest of the codebase simpler, easier to test, and safer
    (no duplicated auth logic or hard-coded URLs).
    """

    def __init__(self):
        # Load Apollo authentication and connection settings from config
        auth_config = load_auth_config()

        # Base URL for Apollo API (normalized to avoid double slashes)
        self.base_url = auth_config["base_url"].rstrip("/")

        # Name of the environment variable that stores the API key
        api_key_env = auth_config["api_key_env"]

        # Read the actual API key from the environment
        # (keeps secrets out of source control)
        self.api_key = os.getenv(api_key_env)

        # Fail fast if the API key is missing to avoid silent auth errors
        if not self.api_key:
            raise ValueError(f"API key not set in environment: {api_key_env}")

    def _headers(self):
        # Standard headers required for all Apollo API requests
        # Centralizing this avoids duplication and ensures consistency
        return {
            "Accept": "application/json",
            "Content-Type": "application/json",
            "x-api-key": self.api_key,
        }

    def _post(self, endpoint: str, payload: dict) -> dict:
        # Construct the full request URL safely
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # Execute a POST request with a timeout to prevent hanging
        r = requests.post(
            url,
            headers=self._headers(),
            json=payload,
            timeout=60
        )

        # Treat any non-2xx response as an error and surface details early
        if r.status_code >= 400:
            raise ValueError(f"Request failed: {r.status_code} - {r.text}")

        # Return parsed JSON response
        return r.json()

    def _get(self, endpoint: str, params: dict) -> dict:
        # Construct the full request URL safely
        url = f"{self.base_url}/{endpoint.lstrip('/')}"

        # Execute a GET request with query parameters
        r = requests.get(
            url,
            headers=self._headers(),
            params=params,
            timeout=60
        )

        # Treat any non-2xx response as an error
        if r.status_code >= 400:
            raise ValueError(f"Request failed: {r.status_code} - {r.text}")

        return r.json()

    # ------------------------
    # Public API methods
    # ------------------------

    def search_people(self, payload: dict) -> dict:
        # Execute a People Search query.
        # Used primarily for counting and segmenting people
        # (e.g. engineers by location).
        return self._post("mixed_people/api_search", payload)

    def enrich_organization(self, domain: str) -> dict:
        # Fetch enriched organization details for a given domain.
        # Typically used to retrieve company name and canonical domain.
        return self._get("organizations/enrich", {"domain": domain})
