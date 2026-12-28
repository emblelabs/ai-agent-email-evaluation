"""Read the original, pinned experiment as data. Never import or execute its code."""
import ast
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ZIP = '545a302b6e7a2ce529a888b9f4f0f321773caba9f8db015382372802addd6f49'
SOURCE = '7b088180370e8d714e1b7fd1577d546eeb5dc9b0a4b275286119a303fe22da83'


def fields(node, known):
    """Read only literal fields, saved names, lists and dict constructors."""
    if isinstance(node, ast.Name):
        return known[node.id]
    if isinstance(node, ast.List):
        out = []
        for child in node.elts:
            if isinstance(child, ast.Starred):
                out.extend(fields(child.value, known))
            else:
                out.append(fields(child, known))
        return out
    if isinstance(node, ast.Dict):
        return {ast.literal_eval(k): fields(v, known) for k, v in zip(node.keys, node.values)}
    if (isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
            and node.func.id == 'dict' and not node.args):
        return {kw.arg: fields(kw.value, known) for kw in node.keywords}
    return ast.literal_eval(node)


def capture(raw):
    if hashlib.sha256(raw).hexdigest() != ZIP:
        raise ValueError('Expected the original published experiment ZIP')
    with ZipFile(io.BytesIO(raw)) as z:
        source = z.read('evaluate.py')
        if hashlib.sha256(source).hexdigest() != SOURCE:
            raise ValueError('Unexpected experiment revision')
        if z.read('requests.csv') != (Path(__file__).resolve().parents[1] / 'vendor/requests.csv').read_bytes():
            raise ValueError('Requests differ from the original archive')
    known = {'message': ''}
    for statement in ast.parse(source).body:
        if isinstance(statement, ast.Assign):
            name = statement.targets[0].id
            if name in ('POLICY', 'ACTIONS', 'PEOPLE', 'SCHEMA'):
                known[name] = fields(statement.value, known)
        if isinstance(statement, ast.FunctionDef) and statement.name == 'infer':
            return fields(statement.body[0].value, known)
    raise ValueError('Missing original request')


if __name__ == '__main__':
    print(json.dumps(capture(Path(sys.argv[1]).read_bytes()), indent=2))
