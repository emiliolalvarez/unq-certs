package main

import (
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"net/url"
	"os"
	"path/filepath"
	"strings"

	"github.com/charmbracelet/huh"
	"github.com/charmbracelet/lipgloss"
	"gopkg.in/yaml.v3"
)

// ── Config ────────────────────────────────────────────────────────────────────

type Config struct {
	BaseDomain    string
	MicrositePort string
	VerifierPort  string
	IssuerName    string
	IssuerEmail   string
	PublicKeyX    string
	PublicKeyY    string

	SepoliaRPCURL  string
	ChainID        string
	Chain          string
	IssuingAddress string
	PrivateKeyPath string

	ExplorerAPIKey string
	AuthSecret     string

	MySQLRootPass string
	MySQLDatabase string
	MySQLUser     string
	MySQLPassword string

	RabbitUser     string
	RabbitPassword string
}

// didDomain returns the full DID host component (domain:port, or just domain if port is 443).
func (c Config) didDomain() string {
	if c.MicrositePort == "443" || c.MicrositePort == "" {
		return c.BaseDomain
	}
	return c.BaseDomain + ":" + c.MicrositePort
}

// verifierBaseURL returns the full public URL of the verifier.
func (c Config) verifierBaseURL() string {
	if c.VerifierPort == "443" || c.VerifierPort == "" {
		return "https://" + c.BaseDomain
	}
	return "https://" + c.BaseDomain + ":" + c.VerifierPort
}

// ── Docker Compose port inference ─────────────────────────────────────────────

type composeFile struct {
	Services map[string]composeService `yaml:"services"`
}

type composeService struct {
	Ports []string `yaml:"ports"`
}

// hostPortForService reads docker-compose.yml and returns the host port for a service.
func hostPortForService(service string) string {
	data, err := os.ReadFile("docker-compose.yml")
	if err != nil {
		return ""
	}
	var cf composeFile
	if err := yaml.Unmarshal(data, &cf); err != nil {
		return ""
	}
	svc, ok := cf.Services[service]
	if !ok {
		return ""
	}
	for _, p := range svc.Ports {
		p = strings.Trim(p, `"`)
		if idx := strings.Index(p, ":"); idx > 0 {
			return p[:idx]
		}
		return p
	}
	return ""
}

// ── Existing config pre-fill ──────────────────────────────────────────────────

func readEnvFile() map[string]string {
	result := map[string]string{}
	data, err := os.ReadFile(".env")
	if err != nil {
		return result
	}
	for _, line := range strings.Split(string(data), "\n") {
		line = strings.TrimSpace(line)
		if line == "" || strings.HasPrefix(line, "#") {
			continue
		}
		parts := strings.SplitN(line, "=", 2)
		if len(parts) != 2 {
			continue
		}
		key := strings.TrimSpace(parts[0])
		val := strings.Trim(strings.TrimSpace(parts[1]), `"`)
		result[key] = val
	}
	return result
}

// parseDIDIssuerID splits "did:web:example.com:8007" into ("example.com", "8007").
func parseDIDIssuerID(issuerID string) (domain, port string) {
	without := strings.TrimPrefix(issuerID, "did:web:")
	parts := strings.Split(without, ":")
	if len(parts) >= 2 {
		last := parts[len(parts)-1]
		isPort := len(last) > 0
		for _, c := range last {
			if c < '0' || c > '9' {
				isPort = false
				break
			}
		}
		if isPort {
			return strings.Join(parts[:len(parts)-1], ":"), last
		}
	}
	return without, ""
}

func parseURLPort(rawURL string) string {
	u, err := url.Parse(rawURL)
	if err != nil {
		return ""
	}
	return u.Port()
}

func readIssuerProfile() (name, email string) {
	data, err := os.ReadFile("shared/did/issuer-profile.json")
	if err != nil {
		return "", ""
	}
	var p struct {
		Name  string `json:"name"`
		Email string `json:"email"`
	}
	_ = json.Unmarshal(data, &p)
	return p.Name, p.Email
}

func readDIDJson() (x, y string) {
	data, err := os.ReadFile("shared/did/did.json")
	if err != nil {
		return "", ""
	}
	var doc struct {
		VerificationMethod []struct {
			PublicKeyJwk struct {
				X string `json:"x"`
				Y string `json:"y"`
			} `json:"publicKeyJwk"`
		} `json:"verificationMethod"`
	}
	_ = json.Unmarshal(data, &doc)
	if len(doc.VerificationMethod) > 0 {
		return doc.VerificationMethod[0].PublicKeyJwk.X, doc.VerificationMethod[0].PublicKeyJwk.Y
	}
	return "", ""
}

// ── Helpers ───────────────────────────────────────────────────────────────────

func orDefault(val, def string) string {
	if val != "" {
		return val
	}
	return def
}

func randomSecret() string {
	b := make([]byte, 32)
	_, _ = rand.Read(b)
	return base64.URLEncoding.EncodeToString(b)
}

func notEmpty(field string) func(string) error {
	return func(s string) error {
		if strings.TrimSpace(s) == "" {
			return fmt.Errorf("%s no puede estar vacío", field)
		}
		return nil
	}
}

func validateEthAddress(s string) error {
	s = strings.TrimSpace(s)
	if len(s) != 42 || !strings.HasPrefix(s, "0x") {
		return fmt.Errorf("debe ser 0x seguido de 40 caracteres hex (42 en total)")
	}
	return nil
}

// ── Main ──────────────────────────────────────────────────────────────────────

func main() {
	header := lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#003366"))
	fmt.Println(header.Render("\n  UNQ Cert — Setup Wizard\n"))
	fmt.Println("  Genera .env, shared/did/did.json e shared/did/issuer-profile.json")
	fmt.Println("  a partir de los templates. Ejecutar desde la raíz del repo.\n")

	// Pre-fill from existing files
	env := readEnvFile()

	micrositeSvc := orDefault(env["UNQ_CERT_MICROSITE_CONTAINER_NAME"], "unq-cert-microsite")
	verifierSvc := orDefault(env["UNQ_CERT_VERIFIER_CONTAINER_NAME"], "unq-cert-verifier")

	defaultMicrositePort := orDefault(hostPortForService(micrositeSvc), "8007")
	defaultVerifierPort := orDefault(hostPortForService(verifierSvc), "8006")

	existingDomain, existingMicrositePort := parseDIDIssuerID(env["ISSUER_ID"])
	existingVerifierPort := parseURLPort(env["VERIFIER_BASE_URL"])
	existingName, existingEmail := readIssuerProfile()
	existingKeyX, existingKeyY := readDIDJson()

	cfg := Config{
		BaseDomain:     existingDomain,
		MicrositePort:  orDefault(existingMicrositePort, defaultMicrositePort),
		VerifierPort:   orDefault(existingVerifierPort, defaultVerifierPort),
		IssuerName:     existingName,
		IssuerEmail:    existingEmail,
		PublicKeyX:     existingKeyX,
		PublicKeyY:     existingKeyY,
		SepoliaRPCURL:  env["SEPOLIA_RPC_URL"],
		ChainID:        orDefault(env["CHAIN_ID"], "11155111"),
		Chain:          orDefault(env["CHAIN"], "ethereum_sepolia"),
		IssuingAddress: env["ISSUING_ADDRESS"],
		PrivateKeyPath: env["PRIVATE_KEY_PATH"],
		ExplorerAPIKey: env["BLOCKCHAIN_EXPLORER_API_KEY"],
		AuthSecret:     orDefault(env["UNQ_AUTH_SECRET"], randomSecret()),
		MySQLRootPass:  env["MYSQL_ROOT_PASSWORD"],
		MySQLDatabase:  orDefault(env["MYSQL_DATABASE"], "certdb"),
		MySQLUser:      orDefault(env["MYSQL_USER"], "certuser"),
		MySQLPassword:  env["MYSQL_PASSWORD"],
		RabbitUser:     orDefault(env["RABBITMQ_USER"], "guest"),
		RabbitPassword: orDefault(env["RABBITMQ_PASSWORD"], "guest"),
	}

	form := huh.NewForm(
		// ── 1: Identidad DID ────────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("1 / 5  ·  Identidad DID").
				Description("El DID del emisor se construye como did:web:{dominio}:{puerto-microsite}.\nAmbos servicios deben ser accesibles públicamente."),
			huh.NewInput().
				Title("Dominio público").
				Placeholder("microcredenciales.unq.edu.ar").
				Value(&cfg.BaseDomain).
				Validate(notEmpty("dominio")),
			huh.NewInput().
				Title("Puerto público del microsite").
				Description(fmt.Sprintf("Inferido de docker-compose.yml: %s", defaultMicrositePort)).
				Value(&cfg.MicrositePort).
				Validate(notEmpty("puerto microsite")),
			huh.NewInput().
				Title("Puerto público del verifier").
				Description(fmt.Sprintf("Inferido de docker-compose.yml: %s", defaultVerifierPort)).
				Value(&cfg.VerifierPort).
				Validate(notEmpty("puerto verifier")),
			huh.NewInput().
				Title("Nombre del emisor").
				Placeholder("Universidad Nacional de Quilmes").
				Value(&cfg.IssuerName).
				Validate(notEmpty("nombre")),
			huh.NewInput().
				Title("Email del emisor").
				Placeholder("certs@unq.edu.ar").
				Value(&cfg.IssuerEmail).
				Validate(notEmpty("email")),
		),

		// ── 1b: Clave pública ────────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("1 / 5  ·  Clave pública EC (secp256k1)").
				Description("Coordenadas X e Y derivadas de la private key del emisor.\nFormato base64url sin padding. Ver shared/did/did.json.sample para referencia."),
			huh.NewInput().
				Title("Public Key X").
				Value(&cfg.PublicKeyX).
				Validate(notEmpty("public key X")),
			huh.NewInput().
				Title("Public Key Y").
				Value(&cfg.PublicKeyY).
				Validate(notEmpty("public key Y")),
		),

		// ── 2: Ethereum ──────────────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("2 / 5  ·  Red Ethereum").
				Description("Nodo RPC y cuenta emisora de certificados en blockchain."),
			huh.NewInput().
				Title("RPC URL").
				Placeholder("https://sepolia.infura.io/v3/<project-id>").
				Value(&cfg.SepoliaRPCURL).
				Validate(notEmpty("RPC URL")),
			huh.NewInput().
				Title("Chain ID").
				Value(&cfg.ChainID),
			huh.NewInput().
				Title("Chain name").
				Value(&cfg.Chain),
			huh.NewInput().
				Title("Issuing address").
				Placeholder("0x...").
				Value(&cfg.IssuingAddress).
				Validate(validateEthAddress),
			huh.NewInput().
				Title("Path absoluto a la private key").
				Placeholder("/home/ubuntu/.certissuer/pk_issuer.txt").
				Value(&cfg.PrivateKeyPath).
				Validate(notEmpty("path")),
		),

		// ── 3: Explorer + Auth ───────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("3 / 5  ·  Blockchain Explorer & Auth").
				Description("API key de Etherscan y secret JWT para el panel de administración."),
			huh.NewInput().
				Title("Etherscan API Key").
				Value(&cfg.ExplorerAPIKey).
				Validate(notEmpty("API key")),
			huh.NewInput().
				Title("Auth secret  (mín. 32 chars)").
				Value(&cfg.AuthSecret).
				Validate(func(s string) error {
					if len(strings.TrimSpace(s)) < 32 {
						return fmt.Errorf("debe tener al menos 32 caracteres")
					}
					return nil
				}),
		),

		// ── 4: MySQL ─────────────────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("4 / 5  ·  Base de datos MySQL").
				Description("Credenciales de la base de datos de certificados."),
			huh.NewInput().
				Title("Root password").
				EchoMode(huh.EchoModePassword).
				Value(&cfg.MySQLRootPass).
				Validate(notEmpty("root password")),
			huh.NewInput().
				Title("Database name").
				Value(&cfg.MySQLDatabase),
			huh.NewInput().
				Title("Usuario").
				Value(&cfg.MySQLUser),
			huh.NewInput().
				Title("Password").
				EchoMode(huh.EchoModePassword).
				Value(&cfg.MySQLPassword).
				Validate(notEmpty("password")),
		),

		// ── 5: RabbitMQ ──────────────────────────────────────────────────────
		huh.NewGroup(
			huh.NewNote().
				Title("5 / 5  ·  RabbitMQ").
				Description("Broker de mensajes entre cert-tools y cert-issuer."),
			huh.NewInput().
				Title("Usuario").
				Value(&cfg.RabbitUser),
			huh.NewInput().
				Title("Password").
				EchoMode(huh.EchoModePassword).
				Value(&cfg.RabbitPassword),
		),
	).WithTheme(huh.ThemeCharm())

	if err := form.Run(); err != nil {
		fmt.Fprintf(os.Stderr, "\nCancelado.\n")
		os.Exit(1)
	}

	info := lipgloss.NewStyle().Foreground(lipgloss.Color("#666666"))
	fmt.Println(info.Render(fmt.Sprintf("\n  DID generado:      did:web:%s", cfg.didDomain())))
	fmt.Println(info.Render(fmt.Sprintf("  Verifier base URL: %s\n", cfg.verifierBaseURL())))

	if err := generateFiles(cfg); err != nil {
		fmt.Fprintf(os.Stderr, "Error al generar archivos: %v\n", err)
		os.Exit(1)
	}

	ok := lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#00AA00"))
	fmt.Println(ok.Render("\n✓ Configuración generada:"))
	fmt.Println("    .env")
	fmt.Println("    shared/did/did.json")
	fmt.Println("    shared/did/issuer-profile.json")
	fmt.Println("\nPróximo paso:  docker compose up -d --build\n")
}

// ── File generation ───────────────────────────────────────────────────────────

func generateFiles(cfg Config) error {
	type outFile struct {
		dst  string
		tmpl string
		vars map[string]string
	}

	files := []outFile{
		{
			dst:  ".env",
			tmpl: ".env.template",
			vars: map[string]string{
				"{{SEPOLIA_RPC_URL}}":             cfg.SepoliaRPCURL,
				"{{CHAIN_ID}}":                    cfg.ChainID,
				"{{BLOCKCHAIN_EXPLORER_API_KEY}}": cfg.ExplorerAPIKey,
				"{{PRIVATE_KEY_PATH}}":            cfg.PrivateKeyPath,
				"{{DID_DOMAIN}}":                  cfg.didDomain(),
				"{{ISSUING_ADDRESS}}":             cfg.IssuingAddress,
				"{{CHAIN}}":                       cfg.Chain,
				"{{RABBITMQ_USER}}":               cfg.RabbitUser,
				"{{RABBITMQ_PASSWORD}}":           cfg.RabbitPassword,
				"{{MYSQL_ROOT_PASSWORD}}":         cfg.MySQLRootPass,
				"{{MYSQL_DATABASE}}":              cfg.MySQLDatabase,
				"{{MYSQL_USER}}":                  cfg.MySQLUser,
				"{{MYSQL_PASSWORD}}":              cfg.MySQLPassword,
				"{{UNQ_AUTH_SECRET}}":             cfg.AuthSecret,
				"{{VERIFIER_BASE_URL}}":           cfg.verifierBaseURL(),
			},
		},
		{
			dst:  "shared/did/did.json",
			tmpl: "shared/did/did.json.template",
			vars: map[string]string{
				"{{DID_DOMAIN}}":   cfg.didDomain(),
				"{{PUBLIC_KEY_X}}": cfg.PublicKeyX,
				"{{PUBLIC_KEY_Y}}": cfg.PublicKeyY,
			},
		},
		{
			dst:  "shared/did/issuer-profile.json",
			tmpl: "shared/did/issuer-profile.json.template",
			vars: map[string]string{
				"{{DID_DOMAIN}}":   cfg.didDomain(),
				"{{ISSUER_NAME}}":  cfg.IssuerName,
				"{{ISSUER_EMAIL}}": cfg.IssuerEmail,
			},
		},
	}

	for _, f := range files {
		if err := writeFromTemplate(f.dst, f.tmpl, f.vars); err != nil {
			return err
		}
	}
	return nil
}

func writeFromTemplate(dst, tmpl string, vars map[string]string) error {
	raw, err := os.ReadFile(tmpl)
	if err != nil {
		return fmt.Errorf("leyendo template %s: %w", tmpl, err)
	}

	content := string(raw)
	for k, v := range vars {
		content = strings.ReplaceAll(content, k, v)
	}

	if _, err := os.Stat(dst); err == nil {
		var overwrite bool
		prompt := huh.NewConfirm().
			Title(fmt.Sprintf("Ya existe %s — ¿sobreescribir?", dst)).
			Affirmative("Sí").
			Negative("No").
			Value(&overwrite)
		if err := prompt.Run(); err != nil || !overwrite {
			fmt.Printf("  Saltando %s\n", dst)
			return nil
		}
	}

	if err := os.MkdirAll(filepath.Dir(dst), 0755); err != nil {
		return fmt.Errorf("creando directorio para %s: %w", dst, err)
	}
	perm := os.FileMode(0644)
	if dst == ".env" {
		perm = 0600
	}
	return os.WriteFile(dst, []byte(content), perm)
}
