# Syncing Universal Skills to Hermes

When skills are installed via `npx skills add`, they land in `~/.agents/skills/`
(the universal multi-agent directory) but are NOT automatically discoverable by
Hermes Agent, even though `npx skills` claims to install for Hermes.

## The Fix

After `npx skills add <repo> --skill <name> -y`:

```bash
mkdir -p ~/AppData/Local/hermes/skills/<category>/<name>
cp ~/.agents/skills/<name>/SKILL.md ~/AppData/Local/hermes/skills/<category>/<name>/SKILL.md
```

Category depends on the skill domain — common choices:
- `creative` — design, UI, frontend, image generation, animation
- `devops` — deployment, CI/CD, infrastructure
- `software-development` — coding patterns, debugging, architecture
- `research` — literature review, paper analysis
- `data-science` — notebooks, analysis, ML

## Finding the Right Skill Name

The `--skill` parameter for `npx skills add` uses the SKILL.md `name:` frontmatter
field, NOT the directory name in the repo. To discover:

```bash
for d in /path/to/repo/skills/*/; do
  echo "$(basename $d): $(head -4 "$d/SKILL.md" | grep 'name:' | sed 's/.*name: //')"
done
```

## Verifying Hermes Discovery

```bash
hermes skills list | grep <name>
# or from within a session:
skill_view(name="<name>")
```

If Hermes doesn't see it, the mirror step above was missed.