# Personal Resume Kit

A Claude skill for job hunting that keeps your resume honest.

Most resume tools tell you to "quantify everything" and estimate when you don't know. This one won't. Every claim on your resume comes from facts you've confirmed, or it stays off. A padded resume gets you an interview you then fail, or a background check you flunk. This skill makes your true story as strong as it can be, and tells you plainly where the gaps are.

## What it does

- **Learns you once.** The first time you use it, it reads your resume and asks you about every cert, tool and number on it: held, training only, used but not admin, or don't claim. That becomes your profile, and it never writes outside it.
- **Checks the fit first.** Paste a job posting and you get strong matches, real gaps, the pay against your floor, and an apply, apply-with-a-caveat or skip recommendation before any file changes.
- **Picks the right resume.** If you keep more than one version (a specialist one and a generalist one, say), it picks the right one for each posting and tells you why.
- **Edits your .docx in place.** Your fonts, bullets and spacing survive. You get a line-by-line list of everything that changed.
- **Sounds like you.** No "results-driven, dynamic, passionate." The author fields in the file are set to your name.
- **Watches for recruiter traps.** It checks for duplicate submissions through different staffing agencies, and it never sends or submits anything without your go-ahead.

It also writes cover letters and recruiter replies under the same rules.

## Install

**Claude.ai:** download `personal-resume-kit.skill` from [Releases](../../releases), then go to Settings → Capabilities → Skills and upload it.

**Claude Code:** copy the `personal-resume-kit` folder (the one with `SKILL.md` in it) into `~/.claude/skills/`.

Then just say something like "tailor my resume to this job" and paste the posting. The first run sets up your profile.

## Your profile

Your facts live in one Markdown file, `resume-profile.md`. Claude Code keeps it at `~/.claude/resume-profile.md`. On Claude.ai, add it to your Project knowledge. It's yours to read and edit. See `references/profile-template.md` for the layout. Never put your SSN, full birth date or passwords in it.

## What's inside

| File | What it is |
|---|---|
| `SKILL.md` | The rules and the workflow |
| `references/profile-template.md` | The profile layout |
| `references/docx-editing.md` | How to edit a Word file without breaking its formatting |
| `scripts/docx_tools.py` | Lists paragraphs, diffs two resumes, checks and fixes author fields, and validates the file. Python standard library only. |

## License

MIT. Free to use, change and share.
