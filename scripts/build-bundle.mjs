#!/usr/bin/env node
// Compiles kernel/, tracks/, corpus/, and platform-sop/q1_checklist.json into workbench/data-bundle.js
import fs from 'node:fs';
import { createHash } from 'node:crypto';
import path from 'node:path';
import { fileURLToPath } from 'node:url';

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const root = path.resolve(__dirname, '..');

const readJson = (rel) => JSON.parse(fs.readFileSync(path.join(root, rel), 'utf8'));
const readText = (rel) => fs.readFileSync(path.join(root, rel), 'utf8');
const readJsonl = (rel) =>
  fs.readFileSync(path.join(root, rel), 'utf8')
    .split(/\r?\n/)
    .filter((l) => l.trim())
    .map((l) => JSON.parse(l));

const tracksDir = path.join(root, 'tracks');
const tracks = {};
for (const name of fs.readdirSync(tracksDir).sort()) {
  const full = path.join(tracksDir, name);
  if (!fs.statSync(full).isDirectory()) continue;
  tracks[name] = {
    id: name,
    fact_sheet: readText(`tracks/${name}/01_fact_sheet.md`),
    accounts: readJson(`tracks/${name}/02_accounts.json`),
    external_data: readJson(`tracks/${name}/03_external_data.json`),
  };
}

const bundle = {
  version: '4.2.0',
  intakeContract: readJson('kernel/intake-contract.json'),
  blocks: readJson('kernel/blocks/12_blocks.json'),
  marketingMenu: readJson('kernel/blocks/marketing_formulas_menu.json'),
  platformRules2026: readJson('platform-sop/three_platform_rules_2026.json'),
  jev24: readJson('kernel/judges/24_jev_questions.json'),
  conflicts: readJson('kernel/judges/conflict_rules.json'),
  hardGate: readJson('kernel/judges/hard_gate_rules.json'),
  prompts: {
    writer: readText('kernel/prompts/01_offensive_writer_prompt.md'),
    judge: readText('kernel/prompts/02_independent_judge_prompt.md'),
  },
  tracks,
  corpus: {
    golden: readJsonl('corpus/golden_scripts.jsonl'),
    negative: readJsonl('corpus/negative_scripts.jsonl'),
    editPairs: readJsonl('corpus/edit_pairs.jsonl'),
  },
  q1Checklist: readJson('platform-sop/q1_checklist.json'),
};

bundle.revision = createHash('sha256').update(JSON.stringify(bundle)).digest('hex');

const outPath = path.join(root, 'workbench/data-bundle.js');
fs.writeFileSync(outPath, `window.KB_BUNDLE = ${JSON.stringify(bundle)};\n`, 'utf8');
console.log(`Built ${outPath} (${(fs.statSync(outPath).size / 1024).toFixed(1)} KB)`);
