"""First-order operators; stable breadth-first AST enumeration."""

import ast

SWAP = {
    ast.Eq: ast.NotEq,
    ast.NotEq: ast.Eq,
    ast.Lt: ast.LtE,
    ast.LtE: ast.Lt,
    ast.Gt: ast.GtE,
    ast.GtE: ast.Gt,
    ast.Add: ast.Sub,
    ast.Sub: ast.Add,
    ast.And: ast.Or,
    ast.Or: ast.And,
}


def candidates(tree: ast.Module):
    for node in ast.walk(tree):
        if isinstance(node, ast.Compare):
            for i, op in enumerate(node.ops):
                if type(op) in SWAP:
                    yield node, i, op
        elif isinstance(node, (ast.BinOp, ast.BoolOp)) and type(node.op) in SWAP:
            yield node, None, node.op


def prepare(source: str, index: int | None) -> list[dict] | str:
    tree = ast.parse(source)
    inventory = []
    for k, (node, i, op) in enumerate(candidates(tree)):
        alternative = SWAP[type(op)]
        if k == index:
            if i is None:
                node.op = alternative()
            else:
                node.ops[i] = alternative()
            return ast.unparse(tree)
        inventory.append(
            {
                "id": k,
                "line": node.lineno,
                "column": node.col_offset,
                "from": type(op).__name__,
                "to": alternative.__name__,
            }
        )
    if index is not None:
        raise ValueError("Mutante inexistente")
    return inventory
