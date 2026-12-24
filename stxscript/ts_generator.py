"""Generate @stacks/transactions helpers for callable StxScript functions."""

from .ast_nodes import (
    BufferType,
    ClassDeclaration,
    FunctionDeclaration,
    ListType,
    OptionalType,
    Program,
    SimpleType,
    StringType,
    TupleType,
    Type,
)
from .clarity_generator import ClarityGenerator, to_kebab_case

_SCALARS = {
    "uint": ("bigint", "uint"),
    "int": ("bigint", "int"),
    "bool": ("boolean", "bool"),
    "principal": ("string", "principal"),
}


def _argument(node: Type, value: str) -> tuple[str, str]:
    """Return the TypeScript type and the expression encoding this value."""
    if isinstance(node, SimpleType) and node.name in _SCALARS:
        ts_type, constructor = _SCALARS[node.name]
        return ts_type, f"stacks.Cl.{constructor}({value})"
    if isinstance(node, StringType):
        constructor = "stringUtf8" if node.encoding == "utf8" else "stringAscii"
        return "string", f"stacks.Cl.{constructor}({value})"
    if isinstance(node, BufferType):
        return "Uint8Array", f"stacks.Cl.buffer({value})"
    if isinstance(node, OptionalType):
        inner, encoded = _argument(node.value_type, value)
        return f"{inner} | null", f"{value} === null ? stacks.Cl.none() : stacks.Cl.some({encoded})"
    if isinstance(node, ListType):
        inner, encoded = _argument(node.element_type, "item")
        return f"Array<{inner}>", f"stacks.Cl.list({value}.map(item => {encoded}))"
    if isinstance(node, TupleType):
        fields, entries = [], []
        for name, field in node.fields.items():
            inner, encoded = _argument(field, f"{value}.{name}")
            fields.append(f"{name}: {inner}")
            entries.append(f"{name}: {encoded}")
        return "{ " + "; ".join(fields) + " }", "stacks.Cl.tuple({ " + ", ".join(entries) + " })"
    raise ValueError(f"unsupported parameter type {node.name}")


def _helper(fn: FunctionDeclaration, readonly: bool) -> str:
    fields, values = [], []
    for param in fn.parameters:
        try:
            ts_type, encoded = _argument(param.param_type, f"args.{param.name}")
        except ValueError as exc:
            raise ValueError(f"{fn.name}.{param.name}: {exc}") from exc
        fields.append(f"{param.name}: {ts_type}")
        values.append(encoded)

    options = (
        "Parameters<typeof stacks.fetchCallReadOnlyFunction>[0]"
        if readonly
        else "stacks.ContractCallOptions"
    )
    params = f'options: Omit<{options}, "functionName" | "functionArgs">'
    if fields:
        params += ", args: { " + "; ".join(fields) + " }"
    result = "Promise<stacks.ClarityValue>" if readonly else "stacks.ContractCallOptions"
    call = (
        "{\n    ...options,\n"
        f'    functionName: "{to_kebab_case(fn.name)}",\n'
        f"    functionArgs: [{', '.join(values)}],\n"
        "  }"
    )
    if readonly:
        call = f"stacks.fetchCallReadOnlyFunction({call})"
    return f"export function {fn.name}({params}): {result} {{\n  return {call};\n}}"


def generate_ts(program: Program) -> str:
    helpers = []
    for stmt in program.statements:
        members = (
            stmt.members
            if isinstance(stmt, ClassDeclaration) and "contract" in stmt.decorators
            else [stmt]
        )
        for fn in members:
            if isinstance(fn, FunctionDeclaration):
                readonly = any(d in ClarityGenerator.READONLY_DECORATORS for d in fn.decorators)
                if readonly or "public" in fn.decorators:
                    helpers.append(_helper(fn, readonly))
    if not helpers:
        return "export {};\n"
    return 'import * as stacks from "@stacks/transactions";\n\n' + "\n\n".join(helpers) + "\n"
