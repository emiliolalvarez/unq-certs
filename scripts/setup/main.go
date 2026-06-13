package main

import (
	"crypto/rand"
	"encoding/base64"
	"encoding/json"
	"fmt"
	"os"
	"path/filepath"
	"strconv"
	"strings"

	"github.com/charmbracelet/bubbles/textinput"
	tea "github.com/charmbracelet/bubbletea"
	"github.com/charmbracelet/lipgloss"
	"gopkg.in/yaml.v3"
)

type Config struct {
	BaseDomain    string
	MicrositePort string
	IssuerName    string
	IssuerEmail   string
	IssuerImage   string
	PublicKeyX    string
	PublicKeyY    string

	RPCURL             string
	ChainID            string
	Chain              string
	RPCHeaders         string
	RPCAccessToken     string
	IssuingAddress     string
	PrivateKeyHostPath string

	AuthSecret               string
	RevocationListCapacity   string
	RevocationBaseURL        string
	RevocationHostRemap      string
	RevocationTimeoutSeconds string

	MySQLRootPass string
	MySQLDatabase string
	MySQLUser     string
	MySQLPassword string

	RabbitUser     string
	RabbitPassword string

	SMTPHost     string
	SMTPPort     string
	SMTPUseTLS   string
	SMTPFromAddr string
	SMTPFromName string
	SMTPUser     string
	SMTPPassword string
}

type composeFile struct {
	Services map[string]composeService `yaml:"services"`
}

type composeService struct {
	Ports []string `yaml:"ports"`
}

type screen int

const (
	screenMenu screen = iota
	screenForm
	screenConfirmSave
)

type menuOption int

const (
	optFull menuOption = iota
	optIdentity
	optEthereum
	optAuth
	optMySQL
	optRabbit
	optRevocation
	optEmail
	optExit
)

type formKind int

const (
	formFull formKind = iota
	formIdentity
	formEthereum
	formAuth
	formMySQL
	formRabbit
	formRevocation
	formEmail
)

type fieldDef struct {
	label       string
	placeholder string
	value       *string
	required    bool
	secret      bool
	validator   func(string) error
}

type model struct {
	screen       screen
	menuIndex    int
	exitArmed    bool
	cfg          Config
	form         formKind
	fields       []fieldDef
	inputs       []textinput.Model
	focusIndex   int
	message      string
	messageError bool
	width        int
	height       int
	pendingFiles []outFile
	confirmIndex int
}

type outFile struct {
	dst  string
	tmpl string
	vars map[string]string
	mode string
}

var projectRoot = detectProjectRoot()

var menuItems = []string{
	"Full setup (recomendado)",
	"Configurar identidad DID",
	"Configurar red Ethereum",
	"Configurar auth",
	"Configurar MySQL",
	"Configurar RabbitMQ",
	"Configurar revocación",
	"Configurar servidor SMTP",
	"Salir",
}

const unqLogoASCII = ` _   _ _   _  ____
| | | | \ | |/ __ \
| | | |  \| | |  | |
| |_| | |\  | |__| |
 \___/|_| \_|\___\_\`

func (c Config) didDomain() string {
	if c.MicrositePort == "443" || c.MicrositePort == "" {
		return c.BaseDomain
	}
	return c.BaseDomain + ":" + c.MicrositePort
}

func (c Config) verifierBaseURL() string {
	return "https://" + c.didDomain() + "/verify"
}

func main() {
	cfg := loadConfig()
	m := model{screen: screenMenu, cfg: cfg}
	if warn := identityLoadWarning(cfg); warn != "" {
		m.message = warn
		m.messageError = true
	}
	p := tea.NewProgram(m, tea.WithAltScreen())
	if _, err := p.Run(); err != nil {
		fmt.Fprintf(os.Stderr, "error: %v\n", err)
		os.Exit(1)
	}
}

func identityLoadWarning(cfg Config) string {
	if strings.TrimSpace(cfg.IssuerName) != "" || strings.TrimSpace(cfg.IssuerEmail) != "" || strings.TrimSpace(cfg.IssuerImage) != "" {
		return ""
	}
	profilePath := projectPath("shared/did/issuer-profile.json")
	if _, err := os.Stat(profilePath); err != nil {
		return "No se encontro issuer-profile.json en: " + profilePath
	}
	_, _, _, err := readIssuerProfile()
	if err != nil {
		return "No se pudo leer issuer-profile.json: " + err.Error()
	}
	return "issuer-profile.json se leyo pero name/email/image estan vacios en el archivo."
}

func detectProjectRoot() string {
	if fromEnv := strings.TrimSpace(os.Getenv("UNQ_SETUP_ROOT")); fromEnv != "" {
		if looksLikeProjectRoot(fromEnv) {
			return fromEnv
		}
	}

	wd, err := os.Getwd()
	if err == nil {
		if root, ok := findProjectRootUp(wd); ok {
			return root
		}
	}
	exe, err := os.Executable()
	if err == nil {
		exeDir := filepath.Dir(exe)
		if root, ok := findProjectRootUp(exeDir); ok {
			return root
		}
		if looksLikeProjectRoot(exeDir) {
			return exeDir
		}
		parent := filepath.Dir(exeDir)
		if looksLikeProjectRoot(parent) {
			return parent
		}
	}
	if wd != "" {
		return wd
	}
	return "."
}

func looksLikeProjectRoot(dir string) bool {
	if dir == "" {
		return false
	}
	if _, err := os.Stat(filepath.Join(dir, "shared", "did", "issuer-profile.json")); err == nil {
		if _, err := os.Stat(filepath.Join(dir, "shared", "did", "did.json")); err == nil {
			return true
		}
	}
	if _, err := os.Stat(filepath.Join(dir, "docker-compose.yml")); err == nil {
		return true
	}
	return false
}

func findProjectRootUp(start string) (string, bool) {
	dir := start
	for {
		if looksLikeProjectRoot(dir) {
			return dir, true
		}
		parent := filepath.Dir(dir)
		if parent == dir {
			return "", false
		}
		dir = parent
	}
}

func projectPath(rel string) string {
	return filepath.Join(projectRoot, rel)
}

func (m model) Init() tea.Cmd { return nil }

func (m model) Update(msg tea.Msg) (tea.Model, tea.Cmd) {
	switch msg := msg.(type) {
	case tea.WindowSizeMsg:
		m.width = msg.Width
		m.height = msg.Height
		return m, nil
	case tea.KeyMsg:
		if m.screen == screenMenu {
			return m.updateMenu(msg)
		}
		if m.screen == screenConfirmSave {
			return m.updateConfirmSave(msg)
		}
		return m.updateForm(msg)
	}
	if m.screen == screenForm && len(m.inputs) > 0 {
		updated, cmd := m.inputs[m.focusIndex].Update(msg)
		m.inputs[m.focusIndex] = updated
		return m, cmd
	}
	return m, nil
}

func (m model) updateMenu(k tea.KeyMsg) (tea.Model, tea.Cmd) {
	switch k.String() {
	case "up":
		if m.menuIndex > 0 {
			m.menuIndex--
		}
		m.exitArmed = false
	case "down":
		if m.menuIndex < len(menuItems)-1 {
			m.menuIndex++
		}
		m.exitArmed = false
	case "esc":
		if m.exitArmed {
			return m, tea.Quit
		}
		m.exitArmed = true
		m.message = "Presione ESC nuevamente para salir o elija una opcion."
		m.messageError = false
	case "enter":
		m.exitArmed = false
		return m.selectMenu()
	}
	return m, nil
}

func (m model) selectMenu() (tea.Model, tea.Cmd) {
	opt := menuOption(m.menuIndex)
	switch opt {
	case optExit:
		return m, tea.Quit
	default:
		m.openForm(mapMenuToForm(opt))
		return m, tea.ClearScreen
	}
}

func mapMenuToForm(opt menuOption) formKind {
	switch opt {
	case optIdentity:
		return formIdentity
	case optEthereum:
		return formEthereum
	case optAuth:
		return formAuth
	case optMySQL:
		return formMySQL
	case optRabbit:
		return formRabbit
	case optRevocation:
		return formRevocation
	case optEmail:
		return formEmail
	default:
		return formFull
	}
}

func (m *model) openForm(kind formKind) {
	m.screen = screenForm
	m.form = kind
	m.focusIndex = 0
	m.fields = buildFields(&m.cfg, kind)
	m.inputs = make([]textinput.Model, len(m.fields))
	for i, f := range m.fields {
		ti := textinput.New()
		ti.Placeholder = f.placeholder
		ti.SetValue(*f.value)
		ti.Width = 80
		ti.Prompt = "> "
		if f.secret {
			ti.EchoMode = textinput.EchoPassword
			ti.EchoCharacter = '*'
		}
		if i == 0 {
			ti.Focus()
			ti.PromptStyle = lipgloss.NewStyle().Foreground(lipgloss.Color("#0ea5e9"))
			ti.TextStyle = lipgloss.NewStyle().Foreground(lipgloss.Color("#e5e7eb"))
		} else {
			ti.Blur()
		}
		m.inputs[i] = ti
	}
}

func (m model) updateConfirmSave(k tea.KeyMsg) (tea.Model, tea.Cmd) {
	switch k.String() {
	case "left", "h", "up":
		if m.confirmIndex > 0 {
			m.confirmIndex--
		}
		return m, nil
	case "right", "l", "down":
		if m.confirmIndex < 1 {
			m.confirmIndex++
		}
		return m, nil
	case "esc":
		m.screen = screenForm
		m.message = "Guardado cancelado."
		m.messageError = false
		return m, tea.ClearScreen
	case "enter":
		if m.confirmIndex == 1 {
			m.screen = screenForm
			m.message = "Guardado cancelado."
			m.messageError = false
			return m, tea.ClearScreen
		}
		if err := generateSelectedFiles(m.pendingFiles); err != nil {
			m.screen = screenForm
			m.message = "Error al guardar archivos: " + err.Error()
			m.messageError = true
			return m, tea.ClearScreen
		}
		m.screen = screenForm
		m.message = "Cambios guardados en memoria y archivos."
		m.messageError = false
		return m, tea.ClearScreen
	}
	return m, nil
}

func (m model) updateForm(k tea.KeyMsg) (tea.Model, tea.Cmd) {
	switch k.String() {
	case "esc":
		m.screen = screenMenu
		m.message = ""
		m.messageError = false
		return m, tea.ClearScreen
	case "up":
		if m.focusIndex > 0 {
			m.inputs[m.focusIndex].Blur()
			m.focusIndex--
			m.inputs[m.focusIndex].Focus()
		}
		return m, nil
	case "down", "enter":
		if m.focusIndex < len(m.inputs)-1 {
			m.inputs[m.focusIndex].Blur()
			m.focusIndex++
			m.inputs[m.focusIndex].Focus()
		}
		return m, nil
	case "tab":
		inp := &m.inputs[m.focusIndex]
		if strings.TrimSpace(inp.Value()) == "" && strings.TrimSpace(inp.Placeholder) != "" {
			inp.SetValue(inp.Placeholder)
		}
		return m, nil
	case "ctrl+s":
		m.commitInputs()
		files, err := filesForForm(m.form, m.cfg)
		if err != nil {
			m.message = "No se puede guardar: " + err.Error()
			m.messageError = true
			return m, nil
		}
		if err := validateForFiles(files); err != nil {
			m.message = "No se puede guardar: " + err.Error()
			m.messageError = true
			return m, nil
		}
		m.pendingFiles = files
		m.confirmIndex = 0
		m.screen = screenConfirmSave
		return m, tea.ClearScreen
	}

	if len(m.inputs) == 0 {
		return m, nil
	}
	updated, cmd := m.inputs[m.focusIndex].Update(k)
	m.inputs[m.focusIndex] = updated
	return m, cmd
}

func (m *model) commitInputs() {
	for i := range m.fields {
		val := strings.TrimSpace(m.inputs[i].Value())
		label := m.fields[i].label
		if strings.HasPrefix(label, "RPC headers YAML") {
			m.cfg.RPCHeaders = val
			continue
		}
		switch label {
		case "Dominio publico (sin puerto)":
			m.cfg.BaseDomain = val
		case "Puerto publico del microsite (opcional)":
			m.cfg.MicrositePort = val
		case "Nombre del emisor":
			m.cfg.IssuerName = val
		case "Email del emisor":
			m.cfg.IssuerEmail = val
		case "Image URL o data URI":
			m.cfg.IssuerImage = val
		case "Public Key X":
			m.cfg.PublicKeyX = val
		case "Public Key Y":
			m.cfg.PublicKeyY = val
		case "RPC URL":
			m.cfg.RPCURL = val
		case "Chain ID":
			m.cfg.ChainID = val
		case "Chain", "Chain name", "Chain strategy":
			m.cfg.Chain = val
		case "RPC access token (opcional)":
			m.cfg.RPCAccessToken = val
		case "Issuing address":
			m.cfg.IssuingAddress = val
		case "Path absoluto local a private key":
			m.cfg.PrivateKeyHostPath = val
		case "Auth secret (min. 32 chars)":
			m.cfg.AuthSecret = val
		case "MySQL root password":
			m.cfg.MySQLRootPass = val
		case "MySQL database":
			m.cfg.MySQLDatabase = val
		case "MySQL user":
			m.cfg.MySQLUser = val
		case "MySQL password":
			m.cfg.MySQLPassword = val
		case "RabbitMQ user":
			m.cfg.RabbitUser = val
		case "RabbitMQ password":
			m.cfg.RabbitPassword = val
		case "Capacidad de status list":
			m.cfg.RevocationListCapacity = val
		case "Base URL de revocación":
			m.cfg.RevocationBaseURL = val
		case "Remap host revocación":
			m.cfg.RevocationHostRemap = val
		case "Timeout lookup (segundos)":
			m.cfg.RevocationTimeoutSeconds = val
		case "SMTP host":
			m.cfg.SMTPHost = val
		case "SMTP port":
			m.cfg.SMTPPort = val
		case "SMTP use TLS (true/false)":
			m.cfg.SMTPUseTLS = val
		case "SMTP from address":
			m.cfg.SMTPFromAddr = val
		case "SMTP from name":
			m.cfg.SMTPFromName = val
		case "SMTP user":
			m.cfg.SMTPUser = val
		case "SMTP password":
			m.cfg.SMTPPassword = val
		}
	}
}

func (m model) View() string {
	header := lipgloss.NewStyle().Bold(true).Foreground(lipgloss.Color("#003366"))
	muted := lipgloss.NewStyle().Foreground(lipgloss.Color("#6b7280"))
	errStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#b91c1c"))
	okStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#047857"))
	menuSelected := lipgloss.NewStyle().Foreground(lipgloss.Color("#0ea5e9")).Bold(true)
	menuNormal := lipgloss.NewStyle().Foreground(lipgloss.Color("#d1d5db"))
	focusStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#0ea5e9")).Bold(true)
	labelStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#d1d5db"))
	placeholderStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#4b5563")).Italic(true)
	sectionStyle := lipgloss.NewStyle().Foreground(lipgloss.Color("#22c55e")).Bold(true)

	b := strings.Builder{}
	b.WriteString(header.Render(unqLogoASCII))
	b.WriteString("\n")
	b.WriteString(header.Render("UNQ Certs - Setup Wizard"))
	b.WriteString("\n")
	b.WriteString(muted.Render("Flechas: navegar | TAB: aplicar placeholder | Ctrl+S: guardar | ESC: volver"))
	b.WriteString("\n\n")

	if m.message != "" {
		if m.messageError {
			b.WriteString(errStyle.Render(m.message))
		} else {
			b.WriteString(okStyle.Render(m.message))
		}
		b.WriteString("\n\n")
	}

	if m.screen == screenMenu {
		for i, item := range menuItems {
			prefix := "  "
			styled := menuNormal.Render(item)
			if i == m.menuIndex {
				prefix = "> "
				styled = menuSelected.Render(item)
			}
			b.WriteString(prefix + styled + "\n")
		}
		return finalizeView(b.String(), m.width, m.height)
	}

	if m.screen == screenConfirmSave {
		title := lipgloss.NewStyle().Foreground(lipgloss.Color("#f59e0b")).Bold(true).Render("Confirmar guardado")
		b.WriteString(title + "\n\n")
		b.WriteString("Se van a escribir/sobrescribir estos archivos:\n")
		for _, f := range m.pendingFiles {
			status := "(nuevo)"
			if _, err := os.Stat(projectPath(f.dst)); err == nil {
				status = "(sobrescribe)"
			}
			b.WriteString(" - " + f.dst + " " + status + "\n")
		}
		b.WriteString("\n")
		yesStyle := menuNormal
		noStyle := menuNormal
		if m.confirmIndex == 0 {
			yesStyle = menuSelected
		} else {
			noStyle = menuSelected
		}
		b.WriteString("[" + yesStyle.Render("Confirmar") + "]   [" + noStyle.Render("Cancelar") + "]\n")
		return finalizeView(b.String(), m.width, m.height)
	}

	b.WriteString(sectionStyle.Render(sectionTitle(m.form)))
	b.WriteString("\n\n")
	start, end := visibleRange(len(m.fields), m.focusIndex, 8)
	if start > 0 {
		b.WriteString(muted.Render("... campos anteriores ...") + "\n\n")
	}
	for i := start; i < end; i++ {
		f := m.fields[i]
		cursor := "  "
		ls := labelStyle
		if i == m.focusIndex {
			cursor = "> "
			ls = focusStyle
		}
		req := ""
		if f.required {
			req = " *"
		}
		b.WriteString(cursor + ls.Render(f.label+req) + "\n")
		if i == m.focusIndex {
			b.WriteString("    " + m.inputs[i].View() + "\n\n")
			continue
		}
		val := strings.TrimSpace(m.inputs[i].Value())
		if val == "" {
			if f.placeholder != "" {
				b.WriteString("    " + placeholderStyle.Render(f.placeholder) + "\n\n")
			} else {
				b.WriteString("\n")
			}
			continue
		}
		if f.secret {
			val = strings.Repeat("*", len(val))
		}
		b.WriteString("    " + val + "\n\n")
	}
	if end < len(m.fields) {
		b.WriteString(muted.Render("... campos siguientes ...") + "\n")
	}

	return finalizeView(b.String(), m.width, m.height)
}

func finalizeView(content string, width, height int) string {
	return frameFill(content, width, height)
}

func frameFill(content string, width, height int) string {
	lines := strings.Split(content, "\n")
	if width > 0 {
		for i, line := range lines {
			pad := width - lipgloss.Width(line)
			if pad > 0 {
				lines[i] = line + strings.Repeat(" ", pad)
			}
		}
	}
	out := strings.Join(lines, "\n")
	if height > 0 {
		lineCount := len(lines)
		if lineCount < height {
			blank := ""
			if width > 0 {
				blank = strings.Repeat(" ", width)
			}
			out += strings.Repeat("\n"+blank, height-lineCount)
		}
	}
	return out
}

func visibleRange(total, focus, maxVisible int) (int, int) {
	if total <= maxVisible {
		return 0, total
	}
	half := maxVisible / 2
	start := focus - half
	if start < 0 {
		start = 0
	}
	end := start + maxVisible
	if end > total {
		end = total
		start = end - maxVisible
	}
	if start < 0 {
		start = 0
	}
	return start, end
}

func sectionTitle(k formKind) string {
	switch k {
	case formIdentity:
		return "Seccion: Identidad DID"
	case formEthereum:
		return "Seccion: Red Ethereum"
	case formAuth:
		return "Seccion: Auth"
	case formMySQL:
		return "Seccion: MySQL"
	case formRabbit:
		return "Seccion: RabbitMQ"
	case formRevocation:
		return "Seccion: Revocación de certificado"
	case formEmail:
		return "Seccion: Servidor SMTP"
	default:
		return "Seccion: Full setup"
	}
}

func buildFields(cfg *Config, k formKind) []fieldDef {
	identity := []fieldDef{
		{label: "Dominio publico (sin puerto)", placeholder: "microcredenciales.unq.edu.ar", value: &cfg.BaseDomain, required: true},
		{label: "Puerto publico del microsite (opcional)", placeholder: "", value: &cfg.MicrositePort},
		{label: "Nombre del emisor", placeholder: "Universidad Nacional de Quilmes", value: &cfg.IssuerName, required: true},
		{label: "Email del emisor", placeholder: "certs@unq.edu.ar", value: &cfg.IssuerEmail, required: true},
		{label: "Image URL o data URI", placeholder: "https://... o data:image/png;base64,...", value: &cfg.IssuerImage},
		{label: "Public Key X", placeholder: "", value: &cfg.PublicKeyX, required: true},
		{label: "Public Key Y", placeholder: "", value: &cfg.PublicKeyY, required: true},
	}
	ethereum := []fieldDef{
		{label: "RPC URL", placeholder: "https://sepolia.infura.io/v3/<project-id> o http://bfa-node:8545", value: &cfg.RPCURL, required: true},
		{label: "Chain ID", placeholder: "11155111", value: &cfg.ChainID},
		{label: "Chain (solo descripción, no afecta lógica)", placeholder: "ethereum (solo referencia)", value: &cfg.Chain},
		{label: "RPC headers YAML (multiples: flow style, ej: [{name: X-Access-Token, env: BLOCKCHAIN_RPC_ACCESS_TOKEN}, {name: X-Client, value: unq-cert}])", placeholder: "[{name: X-Access-Token, env: BLOCKCHAIN_RPC_ACCESS_TOKEN}]", value: &cfg.RPCHeaders},
		{label: "RPC access token (opcional)", placeholder: "", value: &cfg.RPCAccessToken, secret: true},
		{label: "Issuing address", placeholder: "0x...", value: &cfg.IssuingAddress, required: true, validator: validateEthAddress},
		{label: "Path absoluto local a private key", placeholder: defaultPrivateKeyHostPath(), value: &cfg.PrivateKeyHostPath, required: true},
	}
	auth := []fieldDef{
		{label: "Auth secret (min. 32 chars)", placeholder: "", value: &cfg.AuthSecret, required: true},
	}
	revocation := []fieldDef{
		{label: "Capacidad de status list", placeholder: "100000", value: &cfg.RevocationListCapacity, required: true},
		{label: "Base URL de revocación", placeholder: "https://localhost:8005/status/revocation", value: &cfg.RevocationBaseURL, required: true},
		{label: "Remap host revocación", placeholder: "localhost:8005=unq-cert-issuer:8005", value: &cfg.RevocationHostRemap},
		{label: "Timeout lookup (segundos)", placeholder: "10", value: &cfg.RevocationTimeoutSeconds, required: true},
	}
	mysql := []fieldDef{
		{label: "MySQL root password", placeholder: "", value: &cfg.MySQLRootPass, required: true, secret: true},
		{label: "MySQL database", placeholder: "certdb", value: &cfg.MySQLDatabase},
		{label: "MySQL user", placeholder: "certuser", value: &cfg.MySQLUser},
		{label: "MySQL password", placeholder: "", value: &cfg.MySQLPassword, required: true, secret: true},
	}
	rabbit := []fieldDef{{label: "RabbitMQ user", placeholder: "guest", value: &cfg.RabbitUser}, {label: "RabbitMQ password", placeholder: "guest", value: &cfg.RabbitPassword, secret: true}}
	switch k {
	case formIdentity:
		return identity
	case formEthereum:
		return ethereum
	case formAuth:
		return auth
	case formMySQL:
		return mysql
	case formRabbit:
		return rabbit
	case formRevocation:
		return revocation
	case formEmail:
		return []fieldDef{
			{label: "SMTP host", placeholder: "smtp.unq.edu.ar", value: &cfg.SMTPHost},
			{label: "SMTP port", placeholder: "587", value: &cfg.SMTPPort},
			{label: "SMTP use TLS (true/false)", placeholder: "true", value: &cfg.SMTPUseTLS},
			{label: "SMTP from address", placeholder: "no-reply@unq.edu.ar", value: &cfg.SMTPFromAddr},
			{label: "SMTP from name", placeholder: "Universidad Nacional de Quilmes", value: &cfg.SMTPFromName},
			{label: "SMTP user", placeholder: "", value: &cfg.SMTPUser},
			{label: "SMTP password", placeholder: "", value: &cfg.SMTPPassword, secret: true},
		}
	default:
		all := make([]fieldDef, 0, len(identity)+len(ethereum)+len(auth)+len(revocation)+len(mysql)+len(rabbit))
		all = append(all, identity...)
		all = append(all, ethereum...)
		all = append(all, auth...)
		all = append(all, revocation...)
		all = append(all, mysql...)
		all = append(all, rabbit...)
		smtp := []fieldDef{
			{label: "SMTP host", placeholder: "smtp.unq.edu.ar", value: &cfg.SMTPHost},
			{label: "SMTP port", placeholder: "587", value: &cfg.SMTPPort},
			{label: "SMTP use TLS (true/false)", placeholder: "true", value: &cfg.SMTPUseTLS},
			{label: "SMTP from address", placeholder: "no-reply@unq.edu.ar", value: &cfg.SMTPFromAddr},
			{label: "SMTP from name", placeholder: "Universidad Nacional de Quilmes", value: &cfg.SMTPFromName},
			{label: "SMTP user", placeholder: "", value: &cfg.SMTPUser},
			{label: "SMTP password", placeholder: "", value: &cfg.SMTPPassword, secret: true},
		}
		all = append(all, smtp...)
		return all
	}
}

func loadConfig() Config {
	env := readEnvFile()
	yml := readConfigFile()
	micrositeSvc := "unq-cert-microsite"
	inferredMicrositePort := hostPortForService(micrositeSvc)
	existingDomain, existingMicrositePort := parseDIDIssuerID(env["ISSUER_ID"])
	if existingDomain == "" {
		existingDomain, existingMicrositePort = readDIDDomain()
	}
	existingName, existingEmail, existingImage, _ := readIssuerProfile()
	existingKeyX, existingKeyY := readDIDJson()
	return Config{
		BaseDomain:               existingDomain,
		MicrositePort:            orDefault(existingMicrositePort, inferredMicrositePort),
		IssuerName:               existingName,
		IssuerEmail:              existingEmail,
		IssuerImage:              existingImage,
		PublicKeyX:               existingKeyX,
		PublicKeyY:               existingKeyY,
		RPCURL:                   yml.Blockchain.RPCURL,
		ChainID:                  orDefault(yml.Blockchain.ChainID, "11155111"),
		Chain:                    orDefault(yml.Blockchain.Chain, "ethereum"),
		RPCHeaders:               orDefault(formatRPCHeadersForEdit(yml.Blockchain.RPCHeaders), defaultRPCHeadersYAML()),
		RPCAccessToken:           env["BLOCKCHAIN_RPC_ACCESS_TOKEN"],
		IssuingAddress:           yml.Blockchain.IssuingAddress,
		PrivateKeyHostPath:       orDefault(env["PRIVATE_KEY_HOST_PATH"], defaultPrivateKeyHostPath()),
		AuthSecret:               orDefault(env["UNQ_AUTH_SECRET"], randomSecret()),
		RevocationListCapacity:   orDefault(yml.Issuer.RevocationListCapacity, "100000"),
		RevocationBaseURL:        orDefault(yml.Issuer.RevocationBaseURL, "https://localhost:8005/status/revocation"),
		RevocationHostRemap:      orDefault(yml.Verifier.RevocationHostRemap, "localhost:8005=unq-cert-issuer:8005"),
		RevocationTimeoutSeconds: orDefault(yml.Verifier.RevocationTimeoutSeconds, "10"),
		MySQLRootPass:            env["MYSQL_ROOT_PASSWORD"],
		MySQLDatabase:            orDefault(yml.MySQL.DB, "certdb"),
		MySQLUser:                orDefault(yml.MySQL.User, "certuser"),
		MySQLPassword:            env["MYSQL_PASSWORD"],
		RabbitUser:               orDefault(env["RABBITMQ_USER"], "guest"),
		RabbitPassword:           orDefault(env["RABBITMQ_PASSWORD"], "guest"),
		SMTPHost:                 yml.Email.SMTPHost,
		SMTPPort:                 yml.Email.SMTPPort,
		SMTPUseTLS:               yml.Email.SMTPUseTLS,
		SMTPFromAddr:             yml.Email.SMTPFromAddr,
		SMTPFromName:             yml.Email.SMTPFromName,
		SMTPUser:                 env["SMTP_USER"],
		SMTPPassword:             env["SMTP_PASSWORD"],
	}
}

func validateConfigForSave(cfg Config) error {
	if strings.TrimSpace(cfg.BaseDomain) == "" {
		return fmt.Errorf("falta dominio publico")
	}
	if strings.TrimSpace(cfg.IssuerName) == "" {
		return fmt.Errorf("falta nombre del emisor")
	}
	if strings.TrimSpace(cfg.IssuerEmail) == "" {
		return fmt.Errorf("falta email del emisor")
	}
	if strings.TrimSpace(cfg.PublicKeyX) == "" || strings.TrimSpace(cfg.PublicKeyY) == "" {
		return fmt.Errorf("faltan coordenadas de public key (X/Y)")
	}
	if strings.TrimSpace(cfg.RPCURL) == "" {
		return fmt.Errorf("falta RPC URL")
	}
	if err := validateRPCHeaders(cfg.RPCHeaders); err != nil {
		return err
	}
	if err := validateEthAddress(cfg.IssuingAddress); err != nil {
		return fmt.Errorf("issuing address invalida: %w", err)
	}
	if strings.TrimSpace(cfg.PrivateKeyHostPath) == "" {
		return fmt.Errorf("falta path de private key")
	}
	if len(strings.TrimSpace(cfg.AuthSecret)) < 32 {
		return fmt.Errorf("auth secret debe tener al menos 32 caracteres")
	}
	if strings.TrimSpace(cfg.MySQLRootPass) == "" || strings.TrimSpace(cfg.MySQLPassword) == "" {
		return fmt.Errorf("faltan credenciales obligatorias de MySQL")
	}
	return nil
}

func validateRPCHeaders(raw string) error {
	value := strings.TrimSpace(raw)
	if value == "" {
		return nil
	}

	var headers []rpcHeaderConfig
	if err := yaml.Unmarshal([]byte(value), &headers); err != nil {
		return fmt.Errorf("RPC headers debe ser una lista YAML valida")
	}
	for _, h := range headers {
		if strings.TrimSpace(h.Name) == "" {
			return fmt.Errorf("RPC headers requiere name")
		}
		hasEnv := strings.TrimSpace(h.Env) != ""
		hasValue := h.Value != nil
		if hasEnv == hasValue {
			return fmt.Errorf("RPC headers debe definir exactamente uno de env o value por header")
		}
	}

	return nil
}

func validateForFiles(files []outFile) error {
	// Guardado parcial permitido: no bloquear por campos obligatorios
	// que pertenecen a otras secciones del wizard.
	return nil
}

func readEnvFile() map[string]string {
	result := map[string]string{}
	data, err := os.ReadFile(projectPath(".env"))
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
		val := unquoteEnvValue(strings.TrimSpace(parts[1]))
		result[key] = val
	}
	return result
}

func defaultPrivateKeyHostPath() string {
	return projectPath("shared/private/pk_issuer.txt")
}

type stackConfig struct {
	Blockchain struct {
		RPCURL         string            `yaml:"rpc_url"`
		ChainID        string            `yaml:"chain_id"`
		Chain          string            `yaml:"chain"`
		IssuingAddress string            `yaml:"issuing_address"`
		RPCHeaders     []rpcHeaderConfig `yaml:"rpc_headers"`
	} `yaml:"blockchain"`
	Issuer struct {
		RevocationListCapacity string `yaml:"revocation_list_capacity"`
		RevocationBaseURL      string `yaml:"revocation_base_url"`
	} `yaml:"issuer"`
	Verifier struct {
		RevocationHostRemap      string `yaml:"revocation_host_remap"`
		RevocationTimeoutSeconds string `yaml:"revocation_timeout_seconds"`
	} `yaml:"verifier"`
	MySQL struct {
		DB   string `yaml:"db"`
		User string `yaml:"user"`
	} `yaml:"mysql"`
	Email struct {
		SMTPHost     string `yaml:"smtp_host"`
		SMTPPort     string `yaml:"smtp_port"`
		SMTPUseTLS   string `yaml:"smtp_use_tls"`
		SMTPFromAddr string `yaml:"from_address"`
		SMTPFromName string `yaml:"from_name"`
	} `yaml:"email"`
}

type rpcHeaderConfig struct {
	Name  string  `yaml:"name"`
	Env   string  `yaml:"env,omitempty"`
	Value *string `yaml:"value,omitempty"`
}

func readConfigFile() stackConfig {
	var cfg stackConfig
	data, err := os.ReadFile(projectPath("config.yml"))
	if err != nil {
		return cfg
	}
	_ = yaml.Unmarshal(data, &cfg)
	return cfg
}

func defaultRPCHeadersYAML() string { return "[]" }

func rpcHeadersForTemplate(cfg Config) string {
	value := strings.TrimSpace(cfg.RPCHeaders)
	if (value == "" || value == "[]") && strings.TrimSpace(cfg.RPCAccessToken) != "" {
		return "- name: X-Access-Token\n  env: BLOCKCHAIN_RPC_ACCESS_TOKEN"
	}
	return orDefault(value, "[]")
}

func formatRPCHeadersForEdit(headers []rpcHeaderConfig) string {
	if len(headers) == 0 {
		return ""
	}
	parts := make([]string, 0, len(headers))
	for _, h := range headers {
		fields := []string{"name: " + yamlFlowString(h.Name)}
		if strings.TrimSpace(h.Env) != "" {
			fields = append(fields, "env: "+yamlFlowString(h.Env))
		}
		if h.Value != nil {
			fields = append(fields, "value: "+yamlFlowString(*h.Value))
		}
		parts = append(parts, "{"+strings.Join(fields, ", ")+"}")
	}
	return "[" + strings.Join(parts, ", ") + "]"
}

func indentRPCHeaders(raw string) string {
	value := normalizeRPCHeadersForTemplate(raw)
	lines := strings.Split(value, "\n")
	for i, line := range lines {
		lines[i] = "    " + line
	}
	return strings.Join(lines, "\n")
}

func normalizeRPCHeadersForTemplate(raw string) string {
	value := strings.TrimSpace(raw)
	if value == "" {
		return "[]"
	}
	var headers []rpcHeaderConfig
	if err := yaml.Unmarshal([]byte(value), &headers); err != nil {
		return value
	}
	if len(headers) == 0 {
		return "[]"
	}
	data, err := yaml.Marshal(headers)
	if err != nil {
		return value
	}
	return strings.TrimSpace(string(data))
}

func yamlFlowString(value string) string {
	return strconv.Quote(value)
}

func unquoteEnvValue(value string) string {
	if len(value) >= 2 {
		first := value[0]
		last := value[len(value)-1]
		if (first == '"' && last == '"') || (first == '\'' && last == '\'') {
			return value[1 : len(value)-1]
		}
	}
	return value
}

func quoteEnvValue(value string) string {
	if strings.Contains(value, `"`) && !strings.Contains(value, `'`) {
		return "'" + value + "'"
	}
	escaped := strings.ReplaceAll(value, `\`, `\\`)
	escaped = strings.ReplaceAll(escaped, `"`, `\"`)
	return `"` + escaped + `"`
}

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

func readIssuerProfile() (name, email, image string, err error) {
	data, err := os.ReadFile(projectPath("shared/did/issuer-profile.json"))
	if err != nil {
		return "", "", "", err
	}
	var p struct {
		Name  string `json:"name"`
		Email string `json:"email"`
		Image string `json:"image"`
	}
	if err := json.Unmarshal(data, &p); err != nil {
		return "", "", "", err
	}
	return p.Name, p.Email, p.Image, nil
}

func readDIDJson() (x, y string) {
	data, err := os.ReadFile(projectPath("shared/did/did.json"))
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

func readDIDDomain() (domain, port string) {
	data, err := os.ReadFile(projectPath("shared/did/did.json"))
	if err != nil {
		return "", ""
	}
	var doc struct {
		ID string `json:"id"`
	}
	if err := json.Unmarshal(data, &doc); err != nil || doc.ID == "" {
		return "", ""
	}
	return parseDIDIssuerID(doc.ID)
}

func hostPortForService(service string) string {
	data, err := os.ReadFile(projectPath("docker-compose.yml"))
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

func randomSecret() string {
	b := make([]byte, 32)
	_, _ = rand.Read(b)
	return base64.URLEncoding.EncodeToString(b)
}

func orDefault(val, def string) string {
	if val != "" {
		return val
	}
	return def
}

func validateEthAddress(s string) error {
	s = strings.TrimSpace(s)
	if len(s) != 42 || !strings.HasPrefix(s, "0x") {
		return fmt.Errorf("debe ser 0x seguido de 40 caracteres hex")
	}
	return nil
}

func isLocalhostDomain(domain string) bool {
	d := strings.TrimSpace(strings.ToLower(domain))
	if d == "" {
		return false
	}
	if strings.HasPrefix(d, "localhost") {
		return true
	}
	if strings.HasPrefix(d, "127.0.0.1") {
		return true
	}
	return false
}

func deriveDIDHostRemap(didDomain string) string {
	if !isLocalhostDomain(didDomain) {
		return ""
	}
	return didDomain + "=unq-cert-microsite:8007"
}

func didHostRemapYAML(hostRemap string) string {
	parts := strings.SplitN(strings.TrimSpace(hostRemap), "=", 2)
	if len(parts) != 2 || strings.TrimSpace(parts[0]) == "" || strings.TrimSpace(parts[1]) == "" {
		return "    []"
	}
	from := strconv.Quote(strings.TrimSpace(parts[0]))
	to := strconv.Quote(strings.TrimSpace(parts[1]))
	return "    - from: " + from + "\n      to: " + to
}

func allOutFiles(cfg Config) []outFile {
	cfg = hydrateIdentityDefaults(cfg)
	didDomain := cfg.didDomain()
	hostRemap := deriveDIDHostRemap(didDomain)
	emailSMTPHost := orDefault(cfg.SMTPHost, "")
	emailSMTPPort := orDefault(cfg.SMTPPort, "587")
	emailSMTPUseTLS := orDefault(cfg.SMTPUseTLS, "true")
	emailFromAddr := orDefault(cfg.SMTPFromAddr, "no-reply@unq.edu.ar")
	emailFromName := orDefault(cfg.SMTPFromName, "Universidad Nacional de Quilmes")
	return []outFile{
		{dst: "config.yml", tmpl: "config.yml.template", mode: "full", vars: map[string]string{
			"{{BLOCKCHAIN_RPC_URL}}":         cfg.RPCURL,
			"{{CHAIN_ID}}":                   cfg.ChainID,
			"{{CHAIN}}":                      cfg.Chain,
			"{{ISSUING_ADDRESS}}":            cfg.IssuingAddress,
			"{{DID_DOMAIN}}":                 didDomain,
			"{{VERIFIER_BASE_URL}}":          cfg.verifierBaseURL(),
			"{{REVOCATION_LIST_CAPACITY}}":   cfg.RevocationListCapacity,
			"{{REVOCATION_BASE_URL}}":        cfg.RevocationBaseURL,
			"{{REVOCATION_TIMEOUT_SECONDS}}": cfg.RevocationTimeoutSeconds,
			"{{REVOCATION_HOST_REMAP}}":      cfg.RevocationHostRemap,
			"{{MYSQL_DATABASE}}":             cfg.MySQLDatabase,
			"{{MYSQL_USER}}":                 cfg.MySQLUser,
			"{{RPC_HEADERS_YAML}}":           indentRPCHeaders(rpcHeadersForTemplate(cfg)),
			"{{DID_HOST_REMAP_YAML}}":        didHostRemapYAML(hostRemap),
			"{{EMAIL_SMTP_HOST}}":            emailSMTPHost,
			"{{EMAIL_SMTP_PORT}}":            emailSMTPPort,
			"{{EMAIL_SMTP_USE_TLS}}":         emailSMTPUseTLS,
			"{{EMAIL_FROM_ADDRESS}}":         emailFromAddr,
			"{{EMAIL_FROM_NAME}}":            emailFromName,
		}},
		{dst: ".env", tmpl: ".env.template", mode: "full", vars: map[string]string{
			"{{BLOCKCHAIN_RPC_ACCESS_TOKEN}}": cfg.RPCAccessToken,
			"{{PRIVATE_KEY_HOST_PATH}}":       cfg.PrivateKeyHostPath,
			"{{DID_DOMAIN}}":                  didDomain,
			"{{RABBITMQ_USER}}":               cfg.RabbitUser,
			"{{RABBITMQ_PASSWORD}}":           cfg.RabbitPassword,
			"{{MYSQL_ROOT_PASSWORD}}":         cfg.MySQLRootPass,
			"{{MYSQL_DATABASE}}":              cfg.MySQLDatabase,
			"{{MYSQL_USER}}":                  cfg.MySQLUser,
			"{{MYSQL_PASSWORD}}":              cfg.MySQLPassword,
			"{{UNQ_AUTH_SECRET}}":             cfg.AuthSecret,
			"{{SMTP_USER}}":                   cfg.SMTPUser,
			"{{SMTP_PASSWORD}}":               cfg.SMTPPassword,
		}},
		{dst: "shared/did/did.json", tmpl: "shared/did/did.json.template", mode: "full", vars: map[string]string{
			"{{DID_DOMAIN}}":   cfg.didDomain(),
			"{{PUBLIC_KEY_X}}": cfg.PublicKeyX,
			"{{PUBLIC_KEY_Y}}": cfg.PublicKeyY,
		}},
		{dst: "shared/did/issuer-profile.json", tmpl: "shared/did/issuer-profile.json.template", mode: "full", vars: map[string]string{
			"{{DID_DOMAIN}}":   cfg.didDomain(),
			"{{ISSUER_NAME}}":  cfg.IssuerName,
			"{{ISSUER_EMAIL}}": cfg.IssuerEmail,
			"{{ISSUER_IMAGE}}": cfg.IssuerImage,
		}},
	}
}

func hydrateIdentityDefaults(cfg Config) Config {
	name, email, image, _ := readIssuerProfile()
	if strings.TrimSpace(cfg.IssuerName) == "" {
		cfg.IssuerName = name
	}
	if strings.TrimSpace(cfg.IssuerEmail) == "" {
		cfg.IssuerEmail = email
	}
	if strings.TrimSpace(cfg.IssuerImage) == "" {
		cfg.IssuerImage = image
	}
	return cfg
}

func filesForForm(k formKind, cfg Config) ([]outFile, error) {
	if k == formEthereum {
		if err := validateRPCHeaders(cfg.RPCHeaders); err != nil {
			return nil, err
		}
	}
	all := allOutFiles(cfg)
	switch k {
	case formIdentity:
		// Guardado parcial de identidad: permite actualizar DID/perfil y .env derivado.
		return []outFile{all[2], all[3], {dst: "config.yml", tmpl: "config.yml.template", mode: "full", vars: all[0].vars}, {dst: ".env", mode: "partial", vars: all[1].vars}}, nil
	case formEthereum, formAuth, formMySQL, formRabbit, formRevocation:
		return []outFile{{dst: "config.yml", tmpl: "config.yml.template", mode: "full", vars: all[0].vars}, {dst: ".env", mode: "partial", vars: all[1].vars}}, nil
	default:
		return all, nil
	}
}

func generateSelectedFiles(files []outFile) error {
	for _, f := range files {
		if f.dst == ".env" && f.mode == "partial" {
			if err := writeEnvPartial(f.vars); err != nil {
				return err
			}
			continue
		}
		if err := writeFromTemplate(f.dst, f.tmpl, f.vars); err != nil {
			return err
		}
	}
	return nil
}

func writeEnvPartial(vars map[string]string) error {
	keyByPlaceholder := map[string]string{
		"{{BLOCKCHAIN_RPC_ACCESS_TOKEN}}": "BLOCKCHAIN_RPC_ACCESS_TOKEN",
		"{{PRIVATE_KEY_HOST_PATH}}":       "PRIVATE_KEY_HOST_PATH",
		"{{DID_DOMAIN}}":                  "DID_DOMAIN",
		"{{RABBITMQ_USER}}":               "RABBITMQ_USER",
		"{{RABBITMQ_PASSWORD}}":           "RABBITMQ_PASSWORD",
		"{{MYSQL_ROOT_PASSWORD}}":         "MYSQL_ROOT_PASSWORD",
		"{{MYSQL_DATABASE}}":              "MYSQL_DATABASE",
		"{{MYSQL_USER}}":                  "MYSQL_USER",
		"{{MYSQL_PASSWORD}}":              "MYSQL_PASSWORD",
		"{{UNQ_AUTH_SECRET}}":             "UNQ_AUTH_SECRET",
		"{{SMTP_USER}}":                   "SMTP_USER",
		"{{SMTP_PASSWORD}}":               "SMTP_PASSWORD",
	}

	updates := map[string]string{}
	for ph, v := range vars {
		if key, ok := keyByPlaceholder[ph]; ok {
			updates[key] = v
		}
	}
	if len(updates) == 0 {
		return nil
	}

	data, err := os.ReadFile(projectPath(".env"))
	if err != nil {
		if os.IsNotExist(err) {
			return writeFromTemplate(".env", ".env.template", vars)
		}
		return err
	}

	lines := strings.Split(string(data), "\n")
	seen := map[string]bool{}
	for i, line := range lines {
		trim := strings.TrimSpace(line)
		if trim == "" || strings.HasPrefix(trim, "#") || !strings.Contains(line, "=") {
			continue
		}
		parts := strings.SplitN(line, "=", 2)
		key := strings.TrimSpace(parts[0])
		if val, ok := updates[key]; ok {
			lines[i] = fmt.Sprintf("%s=%s", key, quoteEnvValue(val))
			seen[key] = true
		}
	}
	for key, val := range updates {
		if !seen[key] {
			lines = append(lines, fmt.Sprintf("%s=%s", key, quoteEnvValue(val)))
		}
	}

	content := strings.Join(lines, "\n")
	return os.WriteFile(projectPath(".env"), []byte(content), 0600)
}

func generateFiles(cfg Config) error {
	return generateSelectedFiles(allOutFiles(cfg))
}

func writeFromTemplate(dst, tmpl string, vars map[string]string) error {
	raw, err := os.ReadFile(projectPath(tmpl))
	if err != nil {
		return fmt.Errorf("leyendo template %s: %w", tmpl, err)
	}
	content := string(raw)
	for k, v := range vars {
		content = strings.ReplaceAll(content, k, v)
	}
	if strings.HasSuffix(dst, ".json") && !json.Valid([]byte(content)) {
		return fmt.Errorf("template produjo JSON invalido para %s", dst)
	}
	absDst := projectPath(dst)
	if err := os.MkdirAll(filepath.Dir(absDst), 0755); err != nil {
		return fmt.Errorf("creando directorio para %s: %w", dst, err)
	}
	perm := os.FileMode(0644)
	if dst == ".env" {
		perm = 0600
	}
	return os.WriteFile(absDst, []byte(content), perm)
}
