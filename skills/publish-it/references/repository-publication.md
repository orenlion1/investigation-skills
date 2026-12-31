# Link verified files from Doc Storage

This reference owns the read-only handoff from file storage to a published page. For transferring
files, opening a storage pull request, merging an archive, or repairing missing evidence, use the
Doc Storage workflow under separate authorization. A Publish It request
does not authorize these operations. An enabled `DOC_STORAGE_ARCHIVE` setting adds an archive step
before the page write and still needs approval for its files and destination.

## Resolve the destination

Use an existing archive receipt or the saved TASK's `Document storage:` destination.
If neither is present, resolve `DOCUMENT_STORAGE` through Doc Storage using the selected
profiles or workspace settings. Verify the exact stored snapshot, path, revision or manifest
and file list. A configured destination alone does not prove storage. A GitHub or Bitbucket `Publish:` value that refers to a
repository cannot act as a page destination.

## Validate the package

Use a verified, reader-accessible artifact reference. For GitHub and Bitbucket, use a
commit-pinned file URL with the actual archived path. Verify that the selected revision contains
the expected bytes and file mode. Preserve required fragment targets and use the provider's
supported download URL where a direct download is requested. A filesystem path is not a hosted
link. Use a separately verified audience-accessible reference for a file in a filesystem store,
or record the exact missing dependency.

Validate material references at the point of use. Check that hosted archive access is appropriate
for the page's audience. A publisher's ability to read a private store does not prove reader
access. Where an archive or required file is missing, pause the dependent page and report which
separately authorized storage or access check must be completed. Continue independent pages.

## Read back

Keep the archive revision, manifest or verification receipt, and occurrence-level reference
check with the publication record. A page version confirms the publication only. It does not
change the archived files or prove a separately requested archive transfer succeeded.
