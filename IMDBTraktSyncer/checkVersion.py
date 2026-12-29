import re
import urllib.request
import subprocess
import sys

# This fork is not on PyPI; upgrading from there would replace it with the unmaintained original
REPOSITORY = "https://github.com/tikend/IMDB-Trakt-Syncer"
PUBLISHED_PROJECT_FILE = "https://raw.githubusercontent.com/tikend/IMDB-Trakt-Syncer/main/pyproject.toml"

def get_installed_version():
    try:
        result = subprocess.run(
            [sys.executable, '-m', 'pip', 'show', 'IMDBTraktSyncer'],
            capture_output=True,
            text=True,
            check=True
        )
        for line in result.stdout.splitlines():
            if line.startswith("Version:"):
                return line.split()[1]
    except subprocess.CalledProcessError as e:
        print(f"Error: Could not retrieve IMDBTraktSyncer version using '{sys.executable} -m pip': {e}")
    except FileNotFoundError:
        print(f"Error: Python executable '{sys.executable}' does not have pip installed.")

    return None

def get_latest_version():
    try:
        with urllib.request.urlopen(PUBLISHED_PROJECT_FILE, timeout=20) as response:
            project_file = response.read().decode('utf-8')
        match = re.search(r'^version\s*=\s*"([^"]+)"', project_file, re.MULTILINE)
        return match.group(1) if match else None
    except Exception as e:
        print(f"Error retrieving latest version: {e}")
        return None

def compare_versions(installed, latest):
    def parse_version(v):
        return tuple(map(int, v.split('.')))
    
    return parse_version(installed) < parse_version(latest)

def checkVersion():
    installed_version = get_installed_version()
    if not installed_version:
        print("IMDBTraktSyncer is not installed.")
        return

    latest_version = get_latest_version()
    if not latest_version:
        print("Could not retrieve the latest version.")
        return

    if compare_versions(installed_version, latest_version):
        print(f"A new version of IMDBTraktSyncer is available: {latest_version} (installed: {installed_version}).")
        print(f"To update use: python -m pip install --upgrade git+{REPOSITORY}.git")
        print(f"Documentation: {REPOSITORY}")
    # else:
        # print(f"IMDBTraktSyncer is up to date (installed: {installed_version})")