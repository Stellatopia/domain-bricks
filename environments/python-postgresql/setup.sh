#!/usr/bin/env bash
# DB-F51 local development environment: user-level PostgreSQL and per-product
# uv virtual environments. State, configuration and credentials live under
# F51_HOME, outside every Git repository. No root is required.
#
#   setup.sh install   install packages, initialize the cluster, write
#                      configuration/secrets, provision roles and databases,
#                      create the per-product virtual environments
#   setup.sh start | stop | restart | status
#   setup.sh client <environment> [psql options]   connect as the runtime login
#   setup.sh admin <database> [psql options]       connect as the migration authority
#
# Secrets never appear in arguments or output: passwords are generated into
# 0600 passfiles and reach provision.sql through the process environment.
set -euo pipefail

F51_HOME="${F51_HOME:-${XDG_DATA_HOME:-$HOME/.local/share}/stellatopia-f51}"
PG_PORT="${PG_PORT:-5432}"
PYTHON="${PYTHON:-/usr/bin/python3}"

# Ubuntu 24.04 (noble) archive revision of PostgreSQL 16, downloaded with
# apt hash verification and unpacked without installation.
PG_VERSION="16.15-0ubuntu0.24.04.1"
PG_PACKAGES=(postgresql-16 postgresql-client-16 libpq5)
# System packages providing the remaining shared libraries of these binaries
# with JIT disabled.
PG_HOST_LIBS=(libicu74 libxml2 libldap2 libgssapi-krb5-2 libpam0g liblz4-1
	libzstd1 libssl3t64 libreadline8t64)

# One database and one runtime login per product and environment.
PRODUCTS=(lore_library ai_compose_kit)
ENVIRONMENTS=(lore_library_dev lore_library_test ai_compose_kit_dev ai_compose_kit_test)

HERE="$(cd "$(dirname "$0")" && pwd)"
PROBE_REQUIREMENTS="$HERE/probe-requirements.txt"

PG_DEBS="$F51_HOME/pg/debs"
PG_ROOT="$F51_HOME/pg/root"
PG_APP="$F51_HOME/pg/app"
PG_DATA="$F51_HOME/pg/data"
PG_RUN="$F51_HOME/pg/run"
PG_LOG="$F51_HOME/pg/server.log"
export LD_LIBRARY_PATH="$PG_APP/lib:$PG_ROOT/usr/lib/x86_64-linux-gnu${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

die() {
	echo "setup.sh: $*" >&2
	exit 1
}

admin_psql() {
	# Local socket only; the bootstrap superuser has no password and cannot
	# authenticate over TCP.
	"$PG_APP/bin/psql" -X -h "$PG_RUN" -p "$PG_PORT" -U postgres -v ON_ERROR_STOP=1 -q "$@"
}

require_command() {
	command -v "$1" >/dev/null 2>&1 || die "missing command: $1 (see README.md prerequisites)"
}

install_postgres() {
	if [[ -e "$PG_APP/bin/postgres" ]]; then
		echo "PostgreSQL binaries already present in $PG_APP"
		return
	fi
	mkdir -p "$PG_DEBS" "$PG_ROOT" "$PG_APP"
	local package deb
	for package in "${PG_PACKAGES[@]}"; do
		deb="${package}_${PG_VERSION}_amd64.deb"
		if [[ ! -f "$PG_DEBS/$deb" ]]; then
			(cd "$PG_DEBS" && apt-get download "$package=$PG_VERSION")
		fi
		dpkg -x "$PG_DEBS/$deb" "$PG_ROOT"
	done
	ln -sfn "$PG_ROOT/usr/lib/postgresql/16/bin" "$PG_APP/bin"
	ln -sfn "$PG_ROOT/usr/lib/postgresql/16/lib" "$PG_APP/lib"
	ln -sfn "$PG_ROOT/usr/share/postgresql/16" "$PG_APP/share"

	local binary missing=()
	for binary in initdb postgres psql pg_ctl pg_isready; do
		while IFS= read -r line; do missing+=("$binary: $line"); done \
			< <(ldd "$PG_APP/bin/$binary" | grep 'not found' || true)
	done
	((${#missing[@]} == 0)) || die "unresolved shared libraries (install ${PG_HOST_LIBS[*]}): ${missing[*]}"
	echo "PostgreSQL $PG_VERSION unpacked in $PG_APP"
}

init_cluster() {
	if [[ -f "$PG_DATA/PG_VERSION" ]]; then
		echo "Cluster already initialized in $PG_DATA"
		return
	fi
	mkdir -p "$PG_DATA" "$PG_RUN"
	chmod 700 "$PG_DATA" "$PG_RUN"
	"$PG_APP/bin/initdb" -D "$PG_DATA" -U postgres \
		--auth-local=trust --auth-host=scram-sha-256 \
		--encoding=UTF8 --locale=C.UTF-8 --data-checksums >/dev/null
	cat >>"$PG_DATA/postgresql.conf" <<EOF

# DB-F51 local development environment
listen_addresses = '127.0.0.1'
port = $PG_PORT
unix_socket_directories = '$PG_RUN'
shared_buffers = '64MB'
max_connections = 20
jit = off
EOF
	echo "Cluster initialized in $PG_DATA"
}

start() {
	"$PG_APP/bin/pg_ctl" -D "$PG_DATA" -l "$PG_LOG" -w -t 30 start
	status
}

stop() {
	"$PG_APP/bin/pg_ctl" -D "$PG_DATA" -m fast -w -t 60 stop
}

status() {
	if "$PG_APP/bin/pg_ctl" -D "$PG_DATA" status >/dev/null 2>&1; then
		"$PG_APP/bin/pg_isready" -h 127.0.0.1 -p "$PG_PORT" -t 5
	else
		echo "PostgreSQL is stopped (no server process for $PG_DATA)"
		return 3
	fi
}

client() {
	set -a
	source "$F51_HOME/config/$1.env"
	set +a
	shift
	exec "$PG_APP/bin/psql" -X "$@"
}

admin() {
	local database="$1"
	shift
	exec "$PG_APP/bin/psql" -X -h "$PG_RUN" -p "$PG_PORT" -U postgres -d "$database" "$@"
}

write_configuration() {
	local name password
	mkdir -p "$F51_HOME/secrets" "$F51_HOME/config"
	chmod 700 "$F51_HOME/secrets"
	for name in "${ENVIRONMENTS[@]}"; do
		if [[ ! -f "$F51_HOME/secrets/$name.passfile" ]]; then
			password="$("$PYTHON" -c 'import secrets; print(secrets.token_urlsafe(32))')"
			(
				umask 077
				printf '127.0.0.1:%s:%s:%s:%s\n' "$PG_PORT" "$name" "$name" "$password" \
					>"$F51_HOME/secrets/$name.passfile"
			)
		fi
		cat >"$F51_HOME/config/$name.env" <<EOF
PGHOST=127.0.0.1
PGPORT=$PG_PORT
PGDATABASE=$name
PGUSER=$name
PGPASSFILE=$F51_HOME/secrets/$name.passfile
EOF
	done
	echo "Configuration in $F51_HOME/config, secrets in $F51_HOME/secrets"
}

provisioned_counts() {
	admin_psql -d postgres -Atc "SELECT (SELECT count(*) FROM pg_roles WHERE rolname IN ('lore_library_dev', 'lore_library_test', 'ai_compose_kit_dev', 'ai_compose_kit_test')), (SELECT count(*) FROM pg_database WHERE datname IN ('lore_library_dev', 'lore_library_test', 'ai_compose_kit_dev', 'ai_compose_kit_test'))"
}

verify_provisioned() {
	# Prints each environment whose catalog state violates the isolation
	# contract documented in README.md and returns non-zero if there is any.
	local name state failed=0
	state="$(admin_psql -d postgres -Atc "SELECT NOT has_database_privilege('public', 'postgres', 'CONNECT'), NOT has_database_privilege('public', 'template1', 'CONNECT'); SELECT count(*) FROM pg_auth_members m JOIN pg_roles r ON r.oid = m.member WHERE r.rolname IN ('lore_library_dev', 'lore_library_test', 'ai_compose_kit_dev', 'ai_compose_kit_test')")"
	if [[ "$state" != $'t|t\n0' ]]; then
		echo "maintenance databases or role memberships differ from the contract: $(echo "$state" | tr '\n' ' ')"
		failed=1
	fi
	for name in "${ENVIRONMENTS[@]}"; do
		state="$(admin_psql -d "$name" -Atc "SELECT has_database_privilege('$name', current_database(), 'CONNECT'), NOT has_database_privilege('$name', current_database(), 'TEMP'), NOT has_database_privilege('public', current_database(), 'CONNECT'), has_schema_privilege('$name', 'public', 'USAGE'), NOT has_schema_privilege('$name', 'public', 'CREATE'), NOT has_schema_privilege('public', 'public', 'USAGE'), NOT rolsuper AND NOT rolcreatedb AND NOT rolcreaterole AND NOT rolreplication AND NOT rolbypassrls, (SELECT array_agg(DISTINCT e.privilege_type ORDER BY e.privilege_type) = ARRAY['DELETE', 'INSERT', 'SELECT', 'UPDATE'] FROM pg_default_acl d CROSS JOIN LATERAL aclexplode(d.defaclacl) e WHERE d.defaclnamespace = 'public'::regnamespace AND e.grantee = r.oid), (SELECT count(*) = 0 FROM pg_roles o WHERE o.rolname IN ('lore_library_dev', 'lore_library_test', 'ai_compose_kit_dev', 'ai_compose_kit_test') AND o.rolname <> '$name' AND has_database_privilege(o.oid, current_database(), 'CONNECT')) FROM pg_roles r WHERE rolname = '$name'")"
		if [[ "$state" != "t|t|t|t|t|t|t|t|t" ]]; then
			echo "$name differs from the contract (connect,no_TEMP,PUBLIC_connect,schema_usage,no_schema_create,PUBLIC_schema_usage,least_privilege,default_table_privileges,no_other_runtime_login expected t|t|t|t|t|t|t|t|t): '$state'"
			failed=1
		fi
	done
	return "$failed"
}

# provision.sql commits the roles before it creates the databases, so an
# interrupted run can leave a partial state. install either provisions a
# cluster without roles and databases or verifies a complete one. It never
# reports ready for a partial or mismatched state and never drops data.
provision() {
	local counts roles databases name variable password
	counts="$(provisioned_counts)"
	roles="${counts%%|*}"
	databases="${counts##*|}"
	if [[ "$roles" != 0 || "$databases" != 0 ]]; then
		[[ "$roles" == 4 && "$databases" == 4 ]] || die "provisioning is incomplete ($roles of 4 roles, $databases of 4 databases); remove the state directory of a disposable environment or repair with an authorized migration"
		for name in "${ENVIRONMENTS[@]}"; do
			[[ -f "$F51_HOME/secrets/$name.passfile" ]] || die "login $name exists but its passfile is missing; restore the passfile or rotate the password with authorization"
		done
		write_configuration
	verify_provisioned || die "the provisioned state violates the isolation contract"
		echo "Roles and databases already provisioned"
		return
	fi
	write_configuration
	for name in "${ENVIRONMENTS[@]}"; do
		variable="F51_PW_${name^^}"
		password="$(cut -d: -f5- "$F51_HOME/secrets/$name.passfile")"
		printf -v "$variable" '%s' "$password"
		export "$variable"
	done
	admin_psql -d postgres -f "$HERE/provision.sql"
	for variable in "${!F51_PW_@}"; do unset "$variable"; done
	verify_provisioned || die "provisioning did not produce the contracted state"
	echo "Roles and databases provisioned"
}

create_venvs() {
	local product
	for product in "${PRODUCTS[@]}"; do
		if [[ ! -x "$F51_HOME/venvs/$product/bin/python" ]]; then
			uv venv "$F51_HOME/venvs/$product" --python "$PYTHON"
		fi
		uv pip install --python "$F51_HOME/venvs/$product/bin/python" \
			--require-hashes -r "$PROBE_REQUIREMENTS"
	done
}

verify_logins() {
	# Effective check with the configured credentials: each runtime login
	# authenticates and reaches its own database, and no other.
	"$PYTHON" "$HERE/verify.py" --logins ||
		die "the runtime credentials or the cross-database denial do not satisfy the isolation contract"
}

case "${1:-}" in
install)
	require_command uv
	require_command python3
	[[ "$(id -u)" != 0 ]] || die "run as an unprivileged user"
	install_postgres
	init_cluster
	"$PG_APP/bin/pg_ctl" -D "$PG_DATA" status >/dev/null 2>&1 || start
	status || die "the cluster in $PG_DATA does not answer on port $PG_PORT; set PG_PORT to the cluster's port"
	provision
	create_venvs
	verify_logins
	echo "DB-F51 environment ready in $F51_HOME"
	;;
start) start ;;
stop) stop ;;
restart)
	stop
	start
	;;
status) status ;;
client | admin)
	action="$1"
	name="${2:-}"
	[[ -n "$name" ]] || die "usage: setup.sh $action <name> [psql options]"
	shift 2
	"$action" "$name" "$@"
	;;
*)
	die "usage: setup.sh install | start | stop | restart | status | client <environment> | admin <database>"
	;;
esac
