import * as stacks from "@stacks/transactions";

export function checkRows(options: Omit<Parameters<typeof stacks.fetchCallReadOnlyFunction>[0], "functionName" | "functionArgs">, args: { rows: Array<{ myName: string; data: Uint8Array | null; flag: boolean; value: bigint }> }): Promise<stacks.ClarityValue> {
  return stacks.fetchCallReadOnlyFunction({
    ...options,
    functionName: "check-rows",
    functionArgs: [stacks.Cl.list(args.rows.map(item => stacks.Cl.tuple({ myName: stacks.Cl.stringAscii(item.myName), data: item.data === null ? stacks.Cl.none() : stacks.Cl.some(stacks.Cl.buffer(item.data)), flag: stacks.Cl.bool(item.flag), value: stacks.Cl.int(item.value) })))],
  });
}
