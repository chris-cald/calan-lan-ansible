# Flux tooling

Controller-local, default-disabled Flux CLI installation and bootstrap role.

The role uses the executing controller's package manager for
`flux_tooling_package_name` (normally `flux`). For Homebrew, set it to
`fluxcd/tap/flux`. Set an exact package name when the package manager supports
versioned formulas; otherwise it installs the package manager's current
version.

Bootstrap is separate and requires protected paths outside Git:

```yaml
flux_tooling_apply: true
flux_tooling_confirmation: install-flux-tooling
flux_bootstrap_apply: true
flux_bootstrap_confirmation: bootstrap-flux
flux_bootstrap_git_url: ssh://git@example.invalid/platform.git
flux_bootstrap_private_key_file: /protected/flux-git-key
flux_bootstrap_kubeconfig: /protected/kubeconfig
```

Use `playbooks/flux-tooling.yml` from the controller. Never store the Git key,
kubeconfig, or repository URL in this checkout.
