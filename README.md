# dirtree-prune

Print a directory tree with depth, size and ignore limits, then keep each scan in SQLite.

python -m dirtree . --depth 3 --ignore .git,node_modules

Sample output:

```
/home/me/project
|-- src
|   `-- app.py  1.2K
`-- big.bin  4.0K
```

Review saved scans:

python -m dirtree --history
python -m dirtree --largest 5

Run the tests with `python -m unittest discover -s tests`.
