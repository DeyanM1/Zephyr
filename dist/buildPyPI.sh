# build:
uv build -o ./dist/pypi


# upload:
uvx twine upload dist/pypi/*