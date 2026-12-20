import { spawn } from "node:child_process";
import path from "node:path";

const CHECK_TOOLS = new Set(["write", "edit", "apply_patch", "bash"]);

const texPaths = (value) => {
  if (typeof value !== "string") return [];
  const trimmed = value.trim();
  if (trimmed.endsWith(".tex")) return [trimmed];
  return value.match(/[^\s"']+\.tex\b/g) ?? [];
};

const changedTexPaths = (event) => {
  const sources = [
    event?.input,
    event?.args,
    event?.output?.args,
    event?.input?.args,
    event?.output,
  ].filter(Boolean);
  const paths = [];
  for (const source of sources) {
    if (typeof source === "string") {
      paths.push(...texPaths(source));
      continue;
    }
    for (const key of ["path", "filePath", "file", "command", "patchText"]) {
      paths.push(...texPaths(source[key]));
    }
  }
  return [...new Set(paths)];
};

const shouldCheck = (event) => {
  const tool = event?.tool ?? event?.input?.tool;
  return CHECK_TOOLS.has(tool) && changedTexPaths(event).length > 0;
};

const runCheck = (root) =>
  new Promise((resolve, reject) => {
    const script = path.join(root, "tesis", "verificar_latex.sh");
    const child = spawn("zsh", [script], {
      cwd: root,
      stdio: ["ignore", "pipe", "pipe"],
    });
    let output = "";
    child.stdout.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.stderr.on("data", (chunk) => {
      output += chunk.toString();
    });
    child.on("error", reject);
    child.on("close", (code) => {
      if (code === 0) {
        resolve();
      } else {
        reject(
          new Error(
            `La compilación LaTeX falló (código ${code}).\n${output.slice(-4000)}`,
          ),
        );
      }
    });
  });

const createRunner = (root) => {
  let queue = Promise.resolve();
  return () => {
    const run = queue.catch(() => {}).then(() => runCheck(root));
    queue = run;
    return run;
  };
};

// OpenCode V1: el CLI instalado en este proyecto es 1.18.29.
export const LatexCheckPlugin = async ({ directory, worktree }) => {
  const root = path.resolve(worktree ?? directory);
  const run = createRunner(root);
  return {
    "tool.execute.after": async (input, output) => {
      const event = { tool: input?.tool, input, output };
      if (output?.status === "error" || !shouldCheck(event)) return;
      await run();
    },
  };
};

// OpenCode V2: Plugin.define() es identidad; no hace falta una dependencia.
export default {
  id: "tesina.latex-check",
  async setup(ctx) {
    const root = ctx.location.directory;
    const run = createRunner(root);
    await ctx.tool.hook("execute.after", async (event) => {
      if (event.status === "error" || !shouldCheck(event)) return;
      await run();
    });
  },
};
