package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func TestQuoteEnvValueUsesSingleQuotesForJSON(t *testing.T) {
	got := quoteEnvValue(`{"X-Access-Token":"example-token"}`)
	want := `'{"X-Access-Token":"example-token"}'`
	if got != want {
		t.Fatalf("quoteEnvValue() = %q, want %q", got, want)
	}
}

func TestUnquoteEnvValueSupportsSingleQuotedJSON(t *testing.T) {
	got := unquoteEnvValue(`'{"X-Access-Token":"example-token"}'`)
	want := `{"X-Access-Token":"example-token"}`
	if got != want {
		t.Fatalf("unquoteEnvValue() = %q, want %q", got, want)
	}
}

func TestValidateRPCHeadersAcceptsYAMLListWithEnv(t *testing.T) {
	if err := validateRPCHeaders("- name: X-Access-Token\n  env: BLOCKCHAIN_RPC_ACCESS_TOKEN"); err != nil {
		t.Fatalf("validateRPCHeaders() returned unexpected error: %v", err)
	}
}

func TestValidateRPCHeadersRejectsBothEnvAndValue(t *testing.T) {
	if err := validateRPCHeaders("- name: X-Access-Token\n  env: BLOCKCHAIN_RPC_ACCESS_TOKEN\n  value: raw-token"); err == nil {
		t.Fatal("validateRPCHeaders() expected error when both env and value are set")
	}
}

func TestLoadConfigReadsVerifierRevocationHostRemapFromYAML(t *testing.T) {
	tmp := t.TempDir()
	oldRoot := projectRoot
	projectRoot = tmp
	t.Cleanup(func() { projectRoot = oldRoot })

	configYAML := []byte("verifier:\n  revocation_host_remap: custom.example=issuer.internal\n")
	if err := os.WriteFile(filepath.Join(tmp, "config.yml"), configYAML, 0o600); err != nil {
		t.Fatalf("write config.yml: %v", err)
	}

	cfg := loadConfig()
	if cfg.RevocationHostRemap != "custom.example=issuer.internal" {
		t.Fatalf("RevocationHostRemap = %q, want custom YAML value", cfg.RevocationHostRemap)
	}
}

func TestLoadConfigReadsEthereumValuesFromYAML(t *testing.T) {
	tmp := t.TempDir()
	oldRoot := projectRoot
	projectRoot = tmp
	t.Cleanup(func() { projectRoot = oldRoot })

	configYAML := []byte("blockchain:\n  rpc_url: https://sepolia.infura.io/v3/project-id\n  chain: ethereum\n  chain_id: 11155111\n  issuing_address: '0x1234567890123456789012345678901234567890'\n  rpc_headers:\n    - name: X-Access-Token\n      env: BLOCKCHAIN_RPC_ACCESS_TOKEN\n")
	if err := os.WriteFile(filepath.Join(tmp, "config.yml"), configYAML, 0o600); err != nil {
		t.Fatalf("write config.yml: %v", err)
	}

	cfg := loadConfig()
	if cfg.RPCURL != "https://sepolia.infura.io/v3/project-id" {
		t.Fatalf("RPCURL = %q, want YAML value", cfg.RPCURL)
	}
	if cfg.IssuingAddress != "0x1234567890123456789012345678901234567890" {
		t.Fatalf("IssuingAddress = %q, want YAML value", cfg.IssuingAddress)
	}
	if cfg.RPCHeaders != `[{name: "X-Access-Token", env: "BLOCKCHAIN_RPC_ACCESS_TOKEN"}]` {
		t.Fatalf("RPCHeaders = %q, want flow-style YAML value", cfg.RPCHeaders)
	}
}

func TestLoadConfigReadsPrivateKeyHostPathFromEnv(t *testing.T) {
	tmp := t.TempDir()
	oldRoot := projectRoot
	projectRoot = tmp
	t.Cleanup(func() { projectRoot = oldRoot })

	localKeyPath := filepath.Join(tmp, "keys", "issuer.txt")
	env := []byte("PRIVATE_KEY_HOST_PATH=\"" + localKeyPath + "\"\n")
	if err := os.WriteFile(filepath.Join(tmp, ".env"), env, 0o600); err != nil {
		t.Fatalf("write .env: %v", err)
	}

	cfg := loadConfig()
	if cfg.PrivateKeyHostPath != localKeyPath {
		t.Fatalf("PrivateKeyHostPath = %q, want host path from .env", cfg.PrivateKeyHostPath)
	}
}

func TestLoadConfigIgnoresLegacyPrivateKeyPathEnv(t *testing.T) {
	tmp := t.TempDir()
	oldRoot := projectRoot
	projectRoot = tmp
	t.Cleanup(func() { projectRoot = oldRoot })

	localKeyPath := filepath.Join(tmp, "legacy", "pk_issuer.txt")
	env := []byte("PRIVATE_KEY_PATH=\"" + localKeyPath + "\"\n")
	if err := os.WriteFile(filepath.Join(tmp, ".env"), env, 0o600); err != nil {
		t.Fatalf("write .env: %v", err)
	}

	cfg := loadConfig()
	want := filepath.Join(tmp, "shared/private/pk_issuer.txt")
	if cfg.PrivateKeyHostPath != want {
		t.Fatalf("PrivateKeyHostPath = %q, want default host path %q", cfg.PrivateKeyHostPath, want)
	}
}

func TestAllOutFilesWritesPrivateKeyHostPathOnlyToEnv(t *testing.T) {
	cfg := Config{PrivateKeyHostPath: "/host/keys/pk_issuer.txt"}
	files := allOutFiles(cfg)

	configVars := files[0].vars
	if _, ok := configVars["{{PRIVATE_KEY_PATH}}"]; ok {
		t.Fatal("config vars must not include private key path placeholder")
	}

	envVars := files[1].vars
	if envVars["{{PRIVATE_KEY_HOST_PATH}}"] != "/host/keys/pk_issuer.txt" {
		t.Fatalf("env private key host path = %q, want host path", envVars["{{PRIVATE_KEY_HOST_PATH}}"])
	}
}

func TestAllOutFilesWritesLocalhostDIDResolverHostRemapToConfigOnly(t *testing.T) {
	tmp := t.TempDir()
	oldRoot := projectRoot
	projectRoot = tmp
	t.Cleanup(func() { projectRoot = oldRoot })

	compose := []byte("services:\n  unq-cert-microsite:\n    ports:\n      - \"8007:8007\"\n")
	if err := os.WriteFile(filepath.Join(tmp, "docker-compose.yml"), compose, 0o600); err != nil {
		t.Fatalf("write docker-compose.yml: %v", err)
	}

	files := allOutFiles(Config{BaseDomain: "localhost", MicrositePort: "8007"})
	configVars := files[0].vars
	if got := configVars["{{DID_HOST_REMAP_YAML}}"]; got != "    - from: \"localhost:8007\"\n      to: \"unq-cert-microsite:8007\"" {
		t.Fatalf("DID host remap YAML = %q", got)
	}

	envVars := files[1].vars
	if _, ok := envVars["{{DID_WEB_HOST_REMAP}}"]; ok {
		t.Fatal("env vars must not include legacy DID_WEB_HOST_REMAP placeholder")
	}
}

func TestAllOutFilesWritesEmptyDIDResolverHostRemapForNonLocalDomain(t *testing.T) {
	files := allOutFiles(Config{BaseDomain: "microcredenciales.unq.edu.ar"})
	if got := files[0].vars["{{DID_HOST_REMAP_YAML}}"]; got != "    []" {
		t.Fatalf("DID host remap YAML = %q, want empty list", got)
	}
}

func TestAllOutFilesWritesMySQLDatabaseAndUserToConfigAndEnv(t *testing.T) {
	cfg := Config{MySQLDatabase: "customdb", MySQLUser: "customuser"}
	files := allOutFiles(cfg)

	configVars := files[0].vars
	if configVars["{{MYSQL_DATABASE}}"] != "customdb" {
		t.Fatalf("config MYSQL_DATABASE = %q, want customdb", configVars["{{MYSQL_DATABASE}}"])
	}
	if configVars["{{MYSQL_USER}}"] != "customuser" {
		t.Fatalf("config MYSQL_USER = %q, want customuser", configVars["{{MYSQL_USER}}"])
	}

	envVars := files[1].vars
	if envVars["{{MYSQL_DATABASE}}"] != "customdb" {
		t.Fatalf("env MYSQL_DATABASE = %q, want customdb", envVars["{{MYSQL_DATABASE}}"])
	}
	if envVars["{{MYSQL_USER}}"] != "customuser" {
		t.Fatalf("env MYSQL_USER = %q, want customuser", envVars["{{MYSQL_USER}}"])
	}
}

func TestRabbitMQFormDoesNotExposeQueueNames(t *testing.T) {
	cfg := Config{}
	fields := buildFields(&cfg, formRabbit)
	for _, field := range fields {
		if strings.Contains(strings.ToLower(field.label), "queue") {
			t.Fatalf("RabbitMQ form must not expose queue field, got label %q", field.label)
		}
	}
}

func TestValidateRPCHeadersAcceptsFlowStyleOneliner(t *testing.T) {
	if err := validateRPCHeaders("[{name: X-Access-Token, env: BLOCKCHAIN_RPC_ACCESS_TOKEN}]"); err != nil {
		t.Fatalf("validateRPCHeaders() returned unexpected error: %v", err)
	}
}

func TestFormatRPCHeadersForEditUsesSingleLineFlowStyle(t *testing.T) {
	got := formatRPCHeadersForEdit([]rpcHeaderConfig{{Name: "X-Access-Token", Env: "BLOCKCHAIN_RPC_ACCESS_TOKEN"}})
	want := `[{name: "X-Access-Token", env: "BLOCKCHAIN_RPC_ACCESS_TOKEN"}]`
	if got != want {
		t.Fatalf("formatRPCHeadersForEdit() = %q, want %q", got, want)
	}
}

func TestNormalizeRPCHeadersForTemplateWritesValidBlockList(t *testing.T) {
	got := normalizeRPCHeadersForTemplate(`[{name: X-Access-Token, env: BLOCKCHAIN_RPC_ACCESS_TOKEN}, {name: X-Client, value: unq-cert}]`)
	want := "- name: X-Access-Token\n  env: BLOCKCHAIN_RPC_ACCESS_TOKEN\n- name: X-Client\n  value: unq-cert"
	if got != want {
		t.Fatalf("normalizeRPCHeadersForTemplate() = %q, want %q", got, want)
	}
}
