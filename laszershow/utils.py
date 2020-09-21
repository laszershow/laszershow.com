from pathlib import Path

# func to return system agnostic path as a string
def path_str(*args):
	return str(Path(*args))

