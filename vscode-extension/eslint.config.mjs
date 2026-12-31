// ESLint 10 reads only flat config.
import tsPlugin from "@typescript-eslint/eslint-plugin";

export default [
  { ignores: ["out/**", "node_modules/**"] },
  ...tsPlugin.configs["flat/recommended"],
];
