import csv
from pathlib import Path
# Standard library imports for reading CSV files and handling file paths
# in an OS-independent and reliable way.


def load_domains_from_csv(csv_path: str | Path) -> list[str]:
    """
    Load a list of company domains from a CSV file.

    This function is designed to be robust against real-world CSV issues,
    especially those produced by Excel on Windows (encoding differences,
    inconsistent headers, and noisy domain formats).

    Expected CSV format:
    - Must contain a column named 'domain' (case-insensitive).
    - Each row represents one company domain.

    Returns:
        A list of normalized domain strings (e.g. example.com).
    """

    # Normalize the input into a Path object for consistent file handling
    path = Path(csv_path)

    # Fail fast if the CSV file does not exist
    if not path.exists():
        raise FileNotFoundError(f"CSV not found: {path}")

    # Common encodings seen in Windows / Excel / downloaded CSV files.
    # The loader will try each encoding until one succeeds.
    encodings_to_try = ["utf-8-sig", "utf-8", "cp1252", "latin-1", "utf-16"]

    last_error = None

    # Attempt to read the CSV using each encoding until successful
    for encoding in encodings_to_try:
        try:
            domains = []

            # Open the CSV with the current encoding attempt
            with path.open(newline="", encoding=encoding) as f:
                reader = csv.DictReader(f)

                # Ensure the CSV has a header row
                if not reader.fieldnames:
                    raise ValueError("CSV has no header row")

                # Normalize headers to allow case-insensitive matching
                headers = [h.strip().lower() for h in reader.fieldnames]

                # Enforce presence of the required 'domain' column
                if "domain" not in headers:
                    raise ValueError(
                        f"CSV must contain a 'domain' column. Found: {reader.fieldnames}"
                    )

                # Find the index of the domain column for robust access
                domain_idx = headers.index("domain")

                # Iterate through each row and extract domains
                for row in reader:
                    values = list(row.values())
                    d = (values[domain_idx] or "").strip().lower()

                    if d:
                        # Normalize common domain noise:
                        # - remove protocol
                        # - remove leading 'www.'
                        # - remove trailing slashes
                        d = d.replace("http://", "").replace("https://", "")
                        if d.startswith("www."):
                            d = d[4:]
                        d = d.rstrip("/")

                        domains.append(d)

            # Treat an empty domain list as an error to avoid silent failures
            if not domains:
                raise ValueError("No domains found in CSV")

            # Log which encoding was successfully used (useful for debugging)
            print(f"CSV encoding detected: {encoding}")

            return domains

        except UnicodeDecodeError as e:
            # Store the last decode error and try the next encoding
            last_error = e
            continue

    # If all encoding attempts fail, raise a clear error
    raise UnicodeDecodeError(
        "csv_loader",
        b"",
        0,
        1,
        f"Unable to decode CSV with encodings {encodings_to_try}. Last error: {last_error}"
    )
