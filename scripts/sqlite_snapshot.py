"""Create a backup or restore a snapshot to a new path, never in place."""
import argparse
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from services.sqlite_backup import snapshot

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('operation', choices=('backup', 'restore'))
parser.add_argument('source')
parser.add_argument('destination')
args = parser.parse_args()
snapshot(args.source, args.destination)
print('SQLite snapshot created and integrity checked.')
