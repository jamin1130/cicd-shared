// No dependencies: the runner executes this file as-is, so nothing needs bundling.
// Inputs arrive as INPUT_<NAME> env vars (name upper-cased, hyphens kept).
// Outputs, state and the summary are written to the files the runner names in env vars.
const fs = require("node:fs");

function input(name) {
  return (process.env[`INPUT_${name.toUpperCase()}`] || "").trim();
}

function append(fileVar, name, value) {
  fs.appendFileSync(process.env[fileVar], `${name}=${value}\n`);
}

const who = input("who-to-greet") || "World";
const greeting = `Hello, ${who}!`;
console.log(greeting);

append("GITHUB_OUTPUT", "greeting", greeting);
append("GITHUB_OUTPUT", "node-version", process.version);
append("GITHUB_STATE", "greeted", who);
fs.appendFileSync(process.env.GITHUB_STEP_SUMMARY, `hello-js greeted **${who}** on Node ${process.version}\n`);
