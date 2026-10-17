# Storage and zpool migration to pve-836-01

This runbook moves existing data drives and ZFS pools from the old server to
`pve-836-01` after the disposable vGPU/Talos/Plex proof passes. It is
operator-driven and deliberately does not store inventories, device serials,
addresses, credentials, pool topology, or controller state in Git.

## Preconditions

- vGPU proof completed: NVIDIA services active, intended mdev defined, Talos
  reports the NVIDIA extension/driver, Kubernetes reports one allocatable GPU,
  and the smoke Job completes.
- Plex proof completed on the new path with disposable/test media or a restored
  config backup: service starts, library/config paths are known, and GPU
  transcoding is verified.
- Current backups are verified outside this repository.
- The old server remains bootable and unchanged until final validation passes.
- All commands below are run from a protected operator shell with `set +x`.

## Record outside Git

Create a protected note containing:

- old server hostname and access method;
- `pve-836-01` access method;
- pool names and dataset mountpoints;
- drive bay-to-serial mapping from the old server;
- expected drive bay-to-serial mapping on `pve-836-01`;
- services using the datasets, especially Plex;
- rollback decision point and operator sign-off.

## Discovery

On the old server:

```sh
zpool status
zpool list
zfs list -o name,mountpoint,canmount,mounted,readonly
lsblk -o NAME,SIZE,MODEL,SERIAL,WWN,FSTYPE,MOUNTPOINTS
```

On `pve-836-01`, before inserting/importing the drives:

```sh
zpool status
zpool list
lsblk -o NAME,SIZE,MODEL,SERIAL,WWN,FSTYPE,MOUNTPOINTS
```

Stop if the target already has conflicting pool names, mountpoints, or drive
identities.

## Stop writers on the old server

```sh
systemctl stop plexmediaserver || true
# Stop any other service listed in the protected note.

zfs list -o name,mounted
zpool status
```

Confirm no service is writing to the datasets. Do not export a busy pool.

## Export and move

On the old server:

```sh
zpool export POOL_NAME
zpool status
```

Power down the old server, move the recorded drives to `pve-836-01`, then boot
or rescan the target.

On `pve-836-01`:

```sh
lsblk -o NAME,SIZE,MODEL,SERIAL,WWN,FSTYPE,MOUNTPOINTS
zpool import
```

Import without changing pool properties first:

```sh
zpool import POOL_NAME
zpool status POOL_NAME
zfs list -o name,mountpoint,canmount,mounted,readonly POOL_NAME
```

Only adjust mountpoints after confirming the imported state matches the
protected note.

## Plex cutover check

```sh
# Update service/container/VM mounts using protected local config, not Git.
# Then start Plex on the new host path.
systemctl start plexmediaserver || true

zfs list -o name,mountpoint,mounted POOL_NAME
zpool status POOL_NAME
```

Validate from the Plex UI or API:

- libraries are present;
- metadata path is correct;
- direct play works;
- one hardware transcode uses the expected NVIDIA path;
- no unexpected library scan or permission storm is running.

## Rollback

Before writing new data on `pve-836-01`, rollback is physical and simple:

1. stop Plex and any writer on `pve-836-01`;
2. `zpool export POOL_NAME`;
3. power down and move drives back to the old server according to the protected
   bay-to-serial note;
4. import the pool on the old server;
5. start old services.

After accepting writes on `pve-836-01`, rollback requires backup restore or a
planned replication reversal. Do not claim a simple drive move rollback after
that point.

## Done criteria

- `zpool status` is clean on `pve-836-01`.
- Expected datasets are mounted at expected paths.
- Plex starts from migrated storage and passes direct play plus GPU transcode.
- Old server remains powered off or read-only until the operator declares the
  rollback window closed.
