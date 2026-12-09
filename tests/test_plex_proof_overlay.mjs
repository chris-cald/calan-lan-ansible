import assert from 'node:assert/strict';
import fs from 'node:fs';
import path from 'node:path';
import { execFileSync } from 'node:child_process';
import test from 'node:test';

const root = path.resolve(import.meta.dirname, '..');
const proofFluxPath = path.join(root, 'kubernetes/clusters/talos/plex-proof.yaml');

test('keeps the Plex proof Flux reconciliation suspended with required protected bindings', () => {
  const source = fs.readFileSync(proofFluxPath, 'utf8');

  assert.match(source, /^apiVersion: kustomize\.toolkit\.fluxcd\.io\/v1$/m);
  assert.match(source, /^kind: Kustomization$/m);
  assert.match(source, /^  name: plex-proof$/m);
  assert.match(source, /^  path: \.\/kubernetes\/clusters\/talos\/apps\/plex-proof$/m);
  assert.match(source, /^  suspend: true$/m);
  assert.match(source, /^  prune: false$/m);
  assert.match(source, /^  postBuild:\n    substituteFrom:\n      - kind: ConfigMap\n        name: plex-proof-bindings$/m);
  assert.match(source, /^  sourceRef:\n    kind: GitRepository\n    name: plex-proof-source$/m);
  assert.doesNotMatch(source, /^        optional: true$/m);
});

function renderProofOverlay() {
  return execFileSync('kubectl', ['kustomize', path.join(root, 'kubernetes/clusters/talos/apps/plex-proof')], {
    encoding: 'utf8',
  });
}

function renderedResource(rendered, kind, name) {
  const resource = rendered.split('\n---\n').find((document) =>
    document.includes(`kind: ${kind}\n`) && document.includes(`  name: ${name}\n`));
  assert.ok(resource, `missing rendered ${kind}/${name}`);
  return resource;
}

test('renders an isolated Plex proof namespace', () => {
  const rendered = renderProofOverlay();

  assert.match(rendered, /kind: Namespace\nmetadata:\n  labels:\n    pod-security\.kubernetes\.io\/enforce: privileged\n  name: plex-proof/);
});

test('renders a retained explicit static Plex proof PV and PVC', () => {
  const rendered = renderProofOverlay();

  assert.match(rendered, /kind: PersistentVolume\nmetadata:\n  name: plex-proof-config/);
  assert.match(rendered, /persistentVolumeReclaimPolicy: Retain/);
  assert.match(rendered, /storage: 10Gi/);
  assert.match(rendered, /local:\n    path: \${PLEX_PROOF_PV_PATH}/);
  assert.match(rendered, /kind: PersistentVolumeClaim\nmetadata:\n  name: plex-proof-config\n  namespace: plex-proof/);
  assert.match(rendered, /storageClassName: ""/);
  assert.match(rendered, /volumeName: plex-proof-config/);
});

test('renders node-scoped NVIDIA and Plex proof workloads with protected immutable bindings', () => {
  const rendered = renderProofOverlay();

  assert.match(rendered, /kind: DaemonSet\nmetadata:\n  name: plex-proof-nvidia-device-plugin\n  namespace: plex-proof/);
  assert.match(rendered, /image: \${PLEX_PROOF_NVIDIA_DEVICE_PLUGIN_IMAGE}/);
  assert.match(renderedResource(rendered, 'DaemonSet', 'plex-proof-nvidia-device-plugin'), /runtimeClassName: \${PLEX_PROOF_RUNTIME_CLASS}/);
  assert.match(rendered, /kind: Deployment\nmetadata:\n  name: plex-proof\n  namespace: plex-proof/);
  assert.match(rendered, /runtimeClassName: \${PLEX_PROOF_RUNTIME_CLASS}/);
  assert.match(rendered, /image: \${PLEX_PROOF_IMAGE}/);
  assert.match(rendered, /name: NVIDIA_DRIVER_CAPABILITIES\n          value: compute,video,utility/);
  assert.match(rendered, /nvidia\.com\/gpu: 1/);
  assert.match(rendered, /claimName: plex-proof-config/);
  assert.doesNotMatch(rendered, /optional: true/);
});

test('renders the fixed NVIDIA runtime class', () => {
  const runtimeClass = renderedResource(renderProofOverlay(), 'RuntimeClass', '${PLEX_PROOF_RUNTIME_CLASS}');
  assert.match(runtimeClass, /handler: nvidia/);
});

test('renders a generic proof Service without a MetalLB-specific shortcut', () => {
  const rendered = renderProofOverlay();

  const service = renderedResource(rendered, 'Service', 'plex-proof');
  assert.match(service, /type: LoadBalancer/);
  assert.match(service, /port: 32400/);
  assert.match(service, /targetPort: plex/);
  assert.match(service, /app: plex-proof/);
  assert.doesNotMatch(service, /metallb\.io/);
});

test('renders DHCP intent without Flux owning runtime lease fields', () => {
  const service = renderedResource(renderProofOverlay(), 'Service', 'plex-proof');
  assert.match(service, /kube-vip\.io\/loadbalancerIPs: 0\.0\.0\.0/);
  assert.match(service, /kube-vip\.io\/macvlanName: plex-proof-dhcp/);
  assert.match(service, /loadBalancerClass: plex-proof-dhcp/);
  assert.doesNotMatch(service, /kube-vip\.io\/(hwaddr|requestedIP|vipHost)/);
  assert.doesNotMatch(service, /loadBalancerIP:/);
});

test('pre-binds storage and both workloads to the one protected proof node', () => {
  const rendered = renderProofOverlay();
  const pv = renderedResource(rendered, 'PersistentVolume', 'plex-proof-config');
  const devicePlugin = renderedResource(rendered, 'DaemonSet', 'plex-proof-nvidia-device-plugin');
  const plex = renderedResource(rendered, 'Deployment', 'plex-proof');
  const hostnameSelector = /nodeSelector:\n        kubernetes\.io\/hostname: \${PLEX_PROOF_NODE_NAME}/;

  assert.match(pv, /claimRef:\n    name: plex-proof-config\n    namespace: plex-proof/);
  assert.match(pv, /nodeAffinity:[\s\S]*values:\n          - \${PLEX_PROOF_NODE_NAME}/);
  assert.match(devicePlugin, hostnameSelector);
  assert.match(plex, hostnameSelector);
  assert.doesNotMatch(rendered, /PLEX_PROOF_NODE_SELECTOR_(KEY|VALUE)/);
});
