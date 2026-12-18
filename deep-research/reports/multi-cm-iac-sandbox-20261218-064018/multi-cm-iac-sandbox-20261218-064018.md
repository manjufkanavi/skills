# Multi-CM IaC Architecture: Terraform × Ansible/Chef/Puppet — Composition, Simulation Sandboxes, and fmt/init/deploy Equivalents

**Date:** 2026-12-18 · **Method:** source-code analysis of `iacgenie-platform` (main) + web research (official docs preferred, cross-checked) · **Context:** IaCGenie generation pipeline + simulated deploy already working for Terraform/OpenTofu on AWS.

---

## 1. Q1 — How does the LLM decide which tool (Ansible/Chef/Puppet) to use? (source-code answer)

**It doesn't. Tool choice is deterministic and human-elected; the LLM never picks a configuration manager.** Evidence from the repo:

- **Election lives on the project row.** Migration `019_projects_cm_tool.py` adds `projects.cm_tool VARCHAR NOT NULL DEFAULT 'none'` with a CHECK constraint pinned to `'none' | 'ansible' | 'chef' | 'puppet'`. The migration docstring is explicit: *"That decision belongs to the project, not to the pipeline invocation… an operator who picks ansible for a project expects every later deploy to converge it."* The user sets this in project settings; the vocabulary is deliberately duplicated at both the DB and API boundaries so typos fail loudly.
- **The pipeline reads it, not an agent.** `routers/pipeline.py::_resolve_project_cm_tool()` runs `SELECT cm_tool FROM projects WHERE id = %(project_id)s` at `POST /start` and passes it into `PipelineEngine.start_pipeline(cm_tool=...)`. Every degradation path (no DB, unknown project, pre-migration column) resolves to `'none'` — CM stages are *skipped*, never guessed. An unsupported value raises HTTP 422 `UNSUPPORTED_CM_TOOL`.
- **Routing is a static DAG edge.** `pipeline_engine.py` maps `CONFIGURE → CmStageAgent("converge")` and `VERIFY → CmStageAgent("verify")`. `ApplyAgent.execute()` ends with: `next_phase = CONFIGURE if state.cm_tool != "none" else COMPLETE`. `CmStageAgent.initialize()` refuses to run without a real elected `cm_tool` (defence in depth).
- **The LLM's actual job is HCL only.** `GeneratorAgent._generate_hcl_code()` calls `ai_service.generate_infrastructure(prompt, provider, ...)` and validates output with `tofu fmt -check`. Grep confirms `services/ai_service.py` contains **zero** mentions of ansible/chef/puppet — the model has no tool-selection surface at all. The LLM re-enters only in the *repair loop* ("Fix with AI" pre-fills the prompt bar with stage diagnostics; budget 3 attempts/stage).
- **Execution is deterministic argv in pinned containers.** `services/cm_runner.py` (`SUPPORTED_CM_TYPES = ("ansible","chef","puppet")`) builds argv lists per tool+mode — no shell, ever:

| tool | converge (mutating) | verify (look-only) |
|---|---|---|
| ansible | `ansible-playbook site.yml -i inventory.ini` | `ansible-playbook site.yml -i inventory.ini --check --diff` |
| chef | `chef-client --once --json-attributes attributes.json` | `inspec exec profiles` *(preflight — see gap below)* |
| puppet | `bolt plan run iacgenie_configure` | `bolt plan show --noop` |

- **The Terraform→CM handoff is code, not conversation.** `services/cm_inventory.py::extract_outputs()` reads the applied stack's `terraform.tfstate` outputs; `build_inventory()` translates them into `{"hosts": [...]}`; `CmStageAgent` writes that inventory onto the binding *before* the container starts, so the workspace always reflects what was actually deployed. Playbook bodies can be pulled from Gitea (`_apply_remote_playbook`) — again a configured fetch, not an LLM choice.
- **Known capability gaps are policed, not papered over.** `docs/FIX-CM-CHEF-CLI-GAP-REPORT.md`: the pinned `cm-chef:1.0.0` image bundles `chef-client/chef-apply/cookstyle/ohai` but **not** `inspec` or `knife` (chef 19.x removed knife — chef/chef#15847; inspec 7 gems ship no executable). `cm_runner.IMAGE_BUNDLED_PROGRAMS` is the empirical "reality table"; policy (`ARGV_ALLOWLIST`) and reality are separate tables, and a missing CLI fails *before* spawn with HTTP 409 `CLI_UNAVAILABLE` instead of an opaque in-container exec error. Puppet's image likewise lacks `librarian-puppet`.

**Implication for "deploy nginx inside an EC2":** the LLM generates the OpenTofu code that creates the EC2 instance; whether nginx is then installed by Ansible/Chef/Puppet was decided earlier by the human on the project row. If you want the LLM to *recommend* a tool, that is a new feature (e.g. a clarify-agent question that writes `projects.cm_tool`), not something the current pipeline does.

---

## 2. Q2 — Can Terraform + Ansible + Chef + Puppet work together as a single IaC code?

**Short answer: not as one language or one file — but yes as one repository, one pipeline, and one contract. That composition is the industry standard, and HashiCorp itself killed the "single file" option.**

### What died: vendor provisioners inside Terraform
Terraform once shipped first-class `chef`, `puppet`, `salt-masterless` and `habitat` provisioners. They were deprecated in 0.13.4 and **removed in 0.15.0** (HashiCorp docs still carry the removal warning; Scalr's guide confirms the same list). Reason: they coupled lifecycles, produced opaque failures, and taint resources when a playbook failed. OpenTofu inherited the same posture — provisioners are documented as "a last resort". So modern TF/OpenTofu code should *never* embed Chef/Puppet/Ansible calls; it should expose data for them.

### The five surviving integration patterns (Kestra/Scalr/HashiCorp sources agree)
1. **`local-exec`/`remote-exec`/`null_resource` bootstrap** — TF creates the VM, then SSHes in to install/converge the CM agent (`knife bootstrap …`, `chef-client -z`, `ansible-playbook …`). Works for demos and single machines; couples lifecycles, no separate logs/retries, config only runs at creation.
2. **Dynamic inventory from TF outputs (the recommended handoff)** — TF renders `inventory.ini` via `templatefile()` from `aws_instance.web[*].private_ip`, or Ansible reads state through the `cloud.terraform` inventory plugin, or cloud plugins (`aws_ec2`) discover hosts by tags TF applied. Clean data handoff; each tool stays independent. *This solves data, not sequencing.*
3. **Ansible drives Terraform** — `community.general.terraform` module runs `terraform apply` from a playbook. Good for Ansible-first teams; TF errors surface through a module wrapper.
4. **CI/CD stage pipeline** — one job per tool (`terraform apply` → artifact → `ansible-playbook`), inventory passed between jobs. Weak on approvals, schedules, Day-2 ops.
5. **Orchestrator platform** — Kestra/Scalr/Argo-style engines sequence the tools as tasks in their own containers and pass outputs between them. One more platform to operate, but it handles requests, approvals and Day-2.

### Chef and Puppet sides confirm the same contract
- Chef docs ("Chef and Terraform"): the chef provisioner is deprecated/removed; use `remote-exec` to install the client + `chef-client -z`, or `local-exec` + `knife bootstrap` against TF outputs; the (separate) Chef *provider* manages Chef Server objects (nodes, data bags) from TF.
- Puppet: identical story — provisioner removed in 0.15; bootstrap agents via generic provisioners or Bolt after TF exposes IPs.

### Why "single IaC code" in one language is the wrong goal
Provisioning (declarative desired-state of *resources*, with remote state + plan/apply gating) and configuration (imperative-ish convergence of *software inside* those resources) have different state models, idempotency semantics and failure modes. Unifying languages exist (Pulumi components can shell out to Ansible; CDK/Crossplane wrap cloud APIs) but they either lose native CM semantics or add an abstraction tax. The mature consensus — and what IaCGenie already implements — is **separation of concerns with a typed handoff**: TF state outputs → inventory/attributes/nodes file → CM converge. IaCGenie's `cm_inventory.extract_outputs() → build_inventory() → ansible inventory.ini / chef attributes.json / bolt inventory.json` is exactly pattern #2, productized.

---

## 3. Q3 — Ways to generate code and deploy it in a simulated sandbox (Floci-class)

Four composable layers; IaCGenie already runs layers A+B+C for the tofu leg.

### Layer A — Cloud API emulation (the Floci layer)
**Floci** (`floci/floci` Docker image, port 4566) is a free, open-source local AWS emulator: drop-in LocalStack replacement (same port convention), any dummy credentials (`test/test/us-east-1`), published compatibility-tested against **OpenTofu 1.9+, Terraform 1.10+, CDK v2** (2,576 compat tests across 5 SDKs + 3 IaC tools). Notable: services that need fidelity (Lambda, RDS, ElastiCache, ECS, EC2…) run on **real Docker containers** underneath rather than shallow mocks; storage modes `memory|persistent|hybrid|wal`; multi-account isolation; sibling emulators `floci-az` (4577), `floci-gcp` (4588), `floci-oci` (4599). Point IaC at it two ways:
- provider `endpoints {}` overrides + `skip_credentials_validation/skip_requesting_account_id/s3_use_path_style` (the "transform profile" trick), or
- `AWS_ENDPOINT_URL=http://localhost:4566` env (newer SDK/provider convention).

Alternatives in the same class: **LocalStack** (widest coverage, token required since Mar 2026, free tier non-commercial), **Moto** (Python, in-process or server mode, zero sign-up), **AWS Emulator** (released by AWS Nov 2026). LocalStack's `lstk terraform` wrapper demonstrates the canonical override mechanism: it writes a temporary `localstack_providers_override.tf` — precisely IaCGenie's `transform` simulation profile design.

### Layer B — Provider mocking (no emulator at all)
`terraform test` + `mock_provider "aws" {}` (TF/OpenTofu 1.7+) generates fake values for computed attributes — module logic unit-tests with zero credentials and zero network. Cheapest possible sandbox; proves structure, not AWS acceptance. Pair with Layer A for integration fidelity.

### Layer C — Execution sandbox for the generated code itself
- **Per-session workspace dirs** + delta-uploaded buffers (IaCGenie's `useTofuStages` FNV-1a delta flush) so server truth can't be clobbered.
- **Pinned runner containers**: argv-only `docker run --rm -v <ws>:/workspace -w /workspace <image> …`, read-only rootfs except workspace, non-root, no docker socket, dropped caps, network segmented to registry + emulator only (IaCGenie §7 guardrails; cm_runner enforces argv allowlists + bundled-program manifest).
- **Stronger isolation for untrusted AI-generated code**: gVisor (runsc), Firecracker microVMs, or E2B-style sandbox services; Dagger pipelines for reproducible fmt/validate/test stages in isolated containers.

### Layer D — Simulating the *configuration management* leg (the part Floci does NOT cover)
Floci emulates cloud APIs; it says nothing about nginx-installed-inside-an-EC2. For the CM leg you simulate the *node*:
- **Ansible:** `molecule` (docker/podman drivers, scenario matrix, testinfra/InSpec verification) is the canonical role-test sandbox; quick path is `ansible-playbook -c local` against a localhost container, plus `--check --diff` dry runs.
- **Chef:** Test Kitchen + **kitchen-dokken** — official `chef/chef` images, commands via `docker exec` (no SSH), converge→verify→destroy in seconds, InSpec verifiers; `chef-client -z` (local mode, in-memory chef-zero server) and `chef-apply recipe.rb` for serverless convergence; `--why-run` for dry runs.
- **Puppet:** **Bolt** plans/tasks/targets over SSH or PCP — target containers directly with an inventory.json; `puppet apply --noop` for single-node dry runs; `pdk` for dev scaffolding.
- **Full-stack topology:** TF applies against Floci (cloud-shaped resources exist as API objects), while the CM leg converges real Docker containers standing in for "instances" (IaCGenie's cm_runner already does this — the container *is* the node). Lifecycle: apply → verify (query emulator/containers) → retain N hours → auto-destroy → archive artifacts; tag everything `iacgenie-{session_id}`; refuse apply unless `sim_target=floci`; no real credentials ever reach the runner; SIMULATED watermark everywhere.

**Coverage honesty matters:** Floci does not emulate everything (IaCGenie's own doc notes EKS/VPC/ELB-class gaps at the time of writing, though newer releases add Docker-backed EC2/ECS). Hence the three-profile strategy: `floci-native` (curated templates within coverage), `transform` (endpoint rewrite + honest "skipped (not emulated)" reporting), `plan-only` (full-fidelity plan, no apply — the safe default for unsupported resource classes).

---

## 4. Q4 — fmt / init / deploy equivalents for Ansible, Chef, Puppet

OpenTofu baseline (IaCGenie's current rail): `tofu fmt -recursive` → `tofu init -input=false` → `validate` → `plan -out=tfplan` → `apply -auto-approve` (+`destroy`). Mapped equivalents, verified against official docs:

| Stage | OpenTofu | Ansible | Chef | Puppet |
|---|---|---|---|---|
| **fmt** | `tofu fmt -recursive` | `ansible-lint --fix` (reformats YAML + rule transforms; `write_list` controls which) — no standalone formatter exists | `cookstyle -a .` (RuboCop-based autocorrect; lint+fix in one tool) | ❌ none official — `puppet-lint` checks style but does **not** autocorrect; `puppet parser validate` for syntax |
| **init** (deps) | `tofu init` (providers/modules) | `ansible-galaxy install -r requirements.yml` (roles/collections; lockfile = requirements.yml) | `berks install` (Berksfile → `Berksfile.lock`) or `librarian-cheff`; policyfile `bundle` | `r10k puppetfile install` (Puppetfile → modules/) or `librarian-puppet install` (`Puppetfile.lock`, transitive resolution — r10k does **not** resolve deps) |
| **validate** | `tofu validate` | `ansible-playbook --syntax-check site.yml` (also an unskippable ansible-lint rule) | `cookstyle .` (style/syntax/logic cops) | `puppet parser validate *.pp` (DSL syntax, no catalog compile); `r10k puppetfile check` |
| **plan / dry-run** | `tofu plan -out=tfplan` | `ansible-playbook --check --diff` (approximate; many modules don't support check mode) | `chef-client --why-run` (why-run mode); InSpec `inspec exec profiles` preflight — chef has **no true noop** | `puppet apply --noop` / `bolt plan show --noop` / `puppet agent --noop` |
| **deploy** | `tofu apply -auto-approve` | `ansible-playbook site.yml -i inventory.ini` (+`ansible-navigator` TUI) | `chef-client --once --json-attributes attributes.json`; local mode `chef-client -z -o 'recipe[x]'`; `chef-apply r.rb`; agentless `chef-client -t TARGET`; `knife bootstrap` to register | `bolt plan run <plan>` / `puppet apply site.pp` / `puppet agent` (pull from master); `bolt task run` ad-hoc |

### Platform caveats found in-repo (they constrain what IaCGenie can offer today)
- **Chef verify gap:** the pinned `cm-chef:1.0.0` image cannot run `inspec exec` (no executable) → the platform returns 409 `CLI_UNAVAILABLE` instead of faking a preview. Practical dry-run inside that image: **`chef-client --why-run`** (ships with chef-client, no extra CLI needed). BYO-mount remains the documented path for inspec/knife.
- **Puppet init gap:** `librarian-puppet` is allowlisted by policy but absent from `puppet-agent:1.x` image → use `r10k puppetfile install` (bundle r10k) or pre-bake modules into the image.
- **Ansible is the cleanest fit:** all four allowlisted CLIs (`ansible-playbook`, `ansible`, `ansible-lint`, `ansible-galaxy`) are present in its pinned image — a full fmt/lint/init/check/deploy rail is implementable today with zero image changes.
- **No CM tool has a real "plan" object.** Only Ansible (`--check`) and Puppet (`--noop`) approximate it; chef's why-run reports intent but produces no reviewable plan artifact with sha binding. If IaCGenie wants plan-approval gates (sha256-bound, like the tofu rail) for CM tools, the honest design is: ansible `--check --diff --stdout-callback` JSON → diff artifact; puppet `--noop`/`--show_diff` JSON → diff artifact; chef why-run log → advisory-only, labeled "not a plan".

---

## 5. Recommendations for IaCGenie (senior-architect view)

1. **Keep tool election human** (`projects.cm_tool`) — it's auditable and typo-proof. If LLM guidance is wanted, add a clarify-agent question whose *answer* writes the column; never let the model choose at deploy time.
2. **Add a per-CM stage rail mirroring the tofu rail**, using only bundled CLIs: ansible → `ansible-lint --fix` / `galaxy install` / `--syntax-check` / `--check --diff` / `ansible-playbook`; chef → `cookstyle -a` / `berks install` / `chef-client --why-run` / `chef-client --once`; puppet → `puppet parser validate` + `puppet-lint` / `r10k puppetfile install` / `bolt plan show --noop` / `bolt plan run`. Extend `IMAGE_BUNDLED_PROGRAMS`-style reality checks before each new argv.
3. **Simulate the CM leg with containers-as-nodes** (already the architecture): molecule/dokken-style ephemeral containers, `--check/--why-run/--noop` as the "plan" chips, Floci for the cloud-API side. Keep the three simulation profiles and the SIMULATED watermark discipline.
4. **Never resurrect vendor provisioners.** The handoff stays TF-state-outputs → inventory (pattern #2). It's the only pattern that survives re-runs, retries and Day-2 drift.

---

## 6. References (top sources)

1. IaCGenie source: `platform/backend/migrations/versions/019_projects_cm_tool.py`, `routers/pipeline.py`, `agents/cm_stage_agent.py`, `agents/apply_agent.py`, `services/cm_runner.py`, `services/cm_inventory.py`, `docs/FIX-CM-CHEF-CLI-GAP-REPORT.md`, `docs/GENERATOR_TOFU_FLOW_SPEC.md`, `docs/TOFU_VERIFY_LOOP_PLAN.md`
2. Floci — repo + docs: github.com/floci-io/floci (emulator family, :4566, Docker-backed services, compat tests), floci.io quick-start
3. HashiCorp — Terraform fmt/validate command docs; provisioner removal warnings (chef/puppet provisioners, 0.13.4 deprecated → 0.15.0 removed); terraform-integrate-ansible-automation-platform validated pattern
4. Chef docs — docs.chef.io/client/18/integrations/terraform ("Chef and Terraform"), ctl_chef_client (local mode, why-run), agentless mode (`-t`), cookstyle (`-a` autocorrect), berkshelf (`berks install`), knife bootstrap, kitchen-dokken (kitchen.ci)
5. Puppet — help.puppet.com `puppet parser` man page; puppetlabs.github.io/puppet-lint; r10k Puppetfile docs; voxpupuli/librarian-puppet README; PE code-manager/Puppetfile docs
6. Ansible — docs.ansible.com lint autofix (`--fix`, write_list) + syntax-check rule; ansible-galaxy requirements.yml
7. Kestra/Scalr guides — "five ways to use Terraform and Ansible together"; provisioner-as-last-resort analyses
8. LocalStack blog — Terraform tests framework + `lstk terraform` override mechanism; aws-samples/localstack-terraform-test; HashiCorp terraform mocking docs (`mock_provider`, 1.7+)
9. devops-daily — late-2026 local emulator landscape (AWS Emulator Nov 2026, Moto server mode, LocalStack token policy)