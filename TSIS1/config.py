import os
from configparser import ConfigParser

BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_config(filename="database.ini", section="postgresql"):
    parser = ConfigParser()
    path = os.path.join(BASE_DIR, filename)

    if not os.path.exists(path):
        # Fallback to parent lab folders if needed
        for alt_folder in ("lab8", "lab7"):
            alt_path = os.path.join(os.path.dirname(BASE_DIR), alt_folder, filename)
            if os.path.exists(alt_path):
                path = alt_path
                break

    if not os.path.exists(path):
        raise FileNotFoundError(f"Config file '{filename}' not found at {path}")

    parser.read(path)

    if not parser.has_section(section):
        raise Exception(f"Section '{section}' not found in the {filename} file")

    params = dict(parser.items(section))

    # Normalize dbname / database parameter for psycopg2
    if "database" in params and "dbname" not in params:
        params["dbname"] = params.pop("database")

    return params


if __name__ == "__main__":
    print("Database configuration:", load_config())
