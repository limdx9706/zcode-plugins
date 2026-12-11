# wait-what

Re-pitch a reply that did not land. When the user says 「说人话」, or signals that the previous
reply was confusing, the skill first adds the missing context, then restates the reply in the
conversation's language using the ubiquitous language defined in the bundled `GLOSSARY.md`
(说人话词表).

Adapted from [mattpocock/skills](https://github.com/mattpocock/skills)
`skills/productivity/wait-what`. The adaptation restates in the conversation's language rather
than ASD-STE100 Simplified Technical English, ships a bundled Chinese glossary as the fallback
when the working repo has none, allows model invocation, and adds `agents/openai.yaml` interface
metadata.

## Contents

| File | Role |
| --- | --- |
| `skills/wait-what/SKILL.md` | the skill: re-pitch instructions and trigger conditions |
| `skills/wait-what/GLOSSARY.md` | 说人话词表: one name per concept, terms, relations, resolved ambiguities |
| `skills/wait-what/agents/openai.yaml` | interface metadata for OpenAI-compatible clients |

## Install

Install `wait-what` from the `limdx-plugins` marketplace (this repo), or copy
`skills/wait-what/` into a skills directory (`~/.zcode/skills/` or `~/.agents/skills/`).

## Usage

Type `/wait-what`, or just tell the agent 说人话 / 没听懂，重讲一遍.
