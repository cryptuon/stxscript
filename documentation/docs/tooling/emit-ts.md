# TypeScript call helpers

Run these commands in a Clarinet project to generate the token contract and its
TypeScript module together.

```sh
npm install @stacks/transactions
stxscript new demo --template token
stxscript build demo/src/token.stx contracts/token.clar --emit-ts token.ts
```

Register `contracts/token.clar` as `token` in `Clarinet.toml`. Start
`clarinet devnet start` and wait for deployment. Save the following as
`balance.ts` beside `token.ts`, replacing the address with your devnet deployer.

```ts
import { Cl } from "@stacks/transactions";
import { getBalance } from "./token";

const deployer = "ST1PQHQKV0RJXZFY1DGX8MNSNYVE3VGZJSRTPGZGM";
getBalance(
  {
    contractAddress: deployer,
    contractName: "token",
    senderAddress: deployer,
    network: "devnet",
  },
  { account: deployer },
).then(value => console.log(Cl.prettyPrint(value)));
```

Run `npx tsx balance.ts` in another terminal. The read-only helper calls
`get-balance` and returns a promise for the raw Clarity value. Public helpers
such as `transfer` return `ContractCallOptions` for your app to sign and submit.

Pass arguments by name. Use `bigint` for integers, `string` for principals and
ASCII strings, `boolean` for flags, `Uint8Array` for buffers, arrays for lists,
objects for tuples and `null` for absent optionals. Omit the second argument
for functions with no parameters. Regenerate the module whenever signatures change.
