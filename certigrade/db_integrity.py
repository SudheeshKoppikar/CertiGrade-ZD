"""Verify schema protection objects against the matching published release.

A valid SQLite file and audit chain do not prove its immutability triggers or
unique constraints still exist. This check never executes SQL from the source
database; it compares SQLite's stored definitions to trusted packaged templates.
"""
from functools import lru_cache
from pathlib import Path
import re
import sqlite3

_TOKENS = re.compile(r"--[^\n]*(?:\n|$)|/\*[\s\S]*?\*/|'(?:''|[^'])*'|\"(?:\"\"|[^\"])*\"|`(?:``|[^`])*`|\[[^\]]*\]|[A-Za-z_][A-Za-z_0-9]*|\d+(?:\.\d+)?|[^\s]", re.M)


def _canonical(sql):
    tokens = []
    for token in _TOKENS.findall(sql or ''):
        if token.startswith(('--', '/*')):
            continue
        if token.startswith("'"):
            tokens.append(token)  # Literal values, including case, are meaningful.
        elif token.startswith(('"', '`', '[')):
            quote = token[0]
            tokens.append(token[1:-1].replace(quote * 2, quote).casefold())
        else:
            tokens.append(token.casefold())
    return tuple(tokens)


def _objects(db):
    return {(kind, name): _canonical(sql) for kind, name, sql in db.execute(
        "SELECT type,name,sql FROM sqlite_master WHERE name NOT LIKE 'sqlite_%' AND sql IS NOT NULL"
    )}


@lru_cache(maxsize=8)
def _expected(schema):
    db = sqlite3.connect(':memory:')
    try:
        db.executescript(schema)
        return _objects(db)
    finally:
        db.close()


def verify_schema(connection, version):
    root = Path(__file__).parent
    if version in ('1', '2', '3', '4'):
        schema = (root / 'schema_history' / f'v{version}.sql').read_text(encoding='utf-8')
    elif version == '5':
        from .service import EXTENSIONS
        schema = '\n'.join((root / name).read_text(encoding='utf-8') for name in
                           ('schema.sql', *(n + '_schema.sql' for n in EXTENSIONS)))
    else:
        raise ValueError('Unsupported database schema version')
    expected, actual = _expected(schema), _objects(connection)
    missing = sorted(set(expected) - set(actual))
    changed = sorted(key for key in expected.keys() & actual.keys() if expected[key] != actual[key])
    unexpected = sorted(set(actual) - set(expected))
    if missing or changed or unexpected:
        details = []
        for label, keys in (('missing', missing), ('changed', changed), ('unexpected', unexpected)):
            if keys:
                details.append(label + ' ' + ', '.join(kind + ':' + name for kind, name in keys[:8]))
        raise ValueError('Database schema object verification failed: ' + '; '.join(details))
    return {'verified': True, 'objects': len(expected), 'schema_version': version}
