from pathlib import Path


# func to return system agnostic path as a string
def path_str(*args):
	return str(Path(*args))

def dotenv_abs_path():
	dotenv_path = Path('.env')
	return dotenv_path.absolute()