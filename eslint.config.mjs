// Checks the JavaScript in the workflow "Validate" (job lint): names that do not exist, double keys, left overs.
// Locally: npx eslint@10
const names = (text) => Object.fromEntries(text.trim().split(/\s+/).map((name) => [name, "readonly"]));
const browser = names(`
  window document navigator location history localStorage sessionStorage customElements console matchMedia getComputedStyle
  setTimeout clearTimeout setInterval clearInterval addEventListener postMessage fetch atob btoa structuredClone Worker
  HTMLElement Event CustomEvent DOMParser File Blob Image URL URLSearchParams TextDecoder TextEncoder Uint8Array`);

export default [
  { ignores: ["**/qr/**", "node_modules/**"] }, // the two QR libraries come from others
  {
    files: ["**/*.js"],
    languageOptions: { ecmaVersion: 2024, sourceType: "module", globals: browser },
    linterOptions: { reportUnusedDisableDirectives: "error" },
    rules: {
      "no-undef": "error", "no-dupe-keys": "error", "no-dupe-args": "error", "no-dupe-class-members": "error", "no-dupe-else-if": "error",
      "no-duplicate-case": "error", "no-unused-vars": "error", "no-unreachable": "error", "no-redeclare": "error", "no-const-assign": "error",
      "no-self-assign": "error", "no-self-compare": "error", "no-constant-binary-expression": "error", "no-unsafe-optional-chaining": "error",
      "no-unsafe-negation": "error", "no-cond-assign": "error", "no-func-assign": "error", "no-import-assign": "error", "no-this-before-super": "error",
      "valid-typeof": "error", "use-isnan": "error", "getter-return": "error", "no-setter-return": "error", "no-sparse-arrays": "error",
    },
  },
];
