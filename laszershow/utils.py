from pathlib import Path

# func to return system agnostic path as a string
def path_str(input_str):
	return str(Path(input_str))

