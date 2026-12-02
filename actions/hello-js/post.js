// Runs at the end of the job. State written by index.js comes back as STATE_<name>.
console.log(`post step: main step greeted ${process.env.STATE_greeted || "nobody"}`);
