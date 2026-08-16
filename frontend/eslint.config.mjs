export default [
  {
    ignores: [".next/**", "node_modules/**", "out/**"],
  },
  {
    files: ["**/*.{js,mjs,cjs}"],
    rules: {
      "no-debugger": "error",
      "no-unused-vars": "warn",
    },
  },
];
