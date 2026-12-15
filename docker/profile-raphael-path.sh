# shellcheck shell=sh
# Installed as /etc/profile.d/raphael.sh. Debian's /etc/profile resets PATH for
# every login shell (`bash -l`, `docker exec <c> bash -l`, ssh, the terminal
# tool's background `bash -lic`), dropping the image's ENV PATH dirs, so bare
# `raphael` exits 127 there. Put them back in the ENV PATH order; dirs a login
# PATH already lists keep their position.
for __raphael_p in /opt/data/.local/bin /opt/raphael/.venv/bin /opt/raphael/bin; do
    case ":$PATH:" in
        *":$__raphael_p:"*) ;;
        *) PATH="$__raphael_p:$PATH" ;;
    esac
done
unset __raphael_p
export PATH
