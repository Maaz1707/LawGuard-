import { cpSync, existsSync, mkdirSync } from "node:fs";
const root = new URL("../", import.meta.url);
const sourceStatic = new URL(".next/static", root);
const targetStatic = new URL(".next/standalone/.next/static", root);
const sourcePublic = new URL("public", root);
const targetPublic = new URL(".next/standalone/public", root);
mkdirSync(targetStatic, { recursive: true });
cpSync(sourceStatic, targetStatic, { recursive: true, force: true });
if (existsSync(sourcePublic)) cpSync(sourcePublic, targetPublic, { recursive: true, force: true });
