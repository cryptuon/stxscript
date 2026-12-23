import * as stacks from "@stacks/transactions";

export function getBalance(options: Omit<Parameters<typeof stacks.fetchCallReadOnlyFunction>[0], "functionName" | "functionArgs">, args: { account: string }): Promise<stacks.ClarityValue> {
  return stacks.fetchCallReadOnlyFunction({
    ...options,
    functionName: "get-balance",
    functionArgs: [stacks.Cl.principal(args.account)],
  });
}

export function getTotalSupply(options: Omit<Parameters<typeof stacks.fetchCallReadOnlyFunction>[0], "functionName" | "functionArgs">): Promise<stacks.ClarityValue> {
  return stacks.fetchCallReadOnlyFunction({
    ...options,
    functionName: "get-total-supply",
    functionArgs: [],
  });
}

export function getDecimals(options: Omit<Parameters<typeof stacks.fetchCallReadOnlyFunction>[0], "functionName" | "functionArgs">): Promise<stacks.ClarityValue> {
  return stacks.fetchCallReadOnlyFunction({
    ...options,
    functionName: "get-decimals",
    functionArgs: [],
  });
}

export function transfer(options: Omit<stacks.ContractCallOptions, "functionName" | "functionArgs">, args: { amount: bigint; recipient: string }): stacks.ContractCallOptions {
  return {
    ...options,
    functionName: "transfer",
    functionArgs: [stacks.Cl.uint(args.amount), stacks.Cl.principal(args.recipient)],
  };
}

export function mint(options: Omit<stacks.ContractCallOptions, "functionName" | "functionArgs">, args: { recipient: string; amount: bigint }): stacks.ContractCallOptions {
  return {
    ...options,
    functionName: "mint",
    functionArgs: [stacks.Cl.principal(args.recipient), stacks.Cl.uint(args.amount)],
  };
}
