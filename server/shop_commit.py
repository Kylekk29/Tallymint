"""Persist a shop revision and its receipt within the caller's transaction."""


def write_revision(c, user, revision, document, iv, operation_id, fingerprint, at):
    changed = c.execute(
        "UPDATE shops SET document=?,iv=?,revision=revision+1 WHERE user=? AND revision=?",
        (document, iv, user, revision),
    ).rowcount
    if changed != 1:
        return False
    c.execute("INSERT INTO operations(user,op_id,created,committed_revision,request_hash) VALUES(?,?,?,?,?)",
              (user, operation_id, at, revision+1, fingerprint))
    c.execute("DELETE FROM operations WHERE created<?", (at-30*86400,))
    return True
