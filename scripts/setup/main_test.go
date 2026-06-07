package main

import "testing"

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

func TestValidateRPCHeadersAcceptsJSONObject(t *testing.T) {
	if err := validateRPCHeaders(`{"X-Access-Token":"example-token"}`); err != nil {
		t.Fatalf("validateRPCHeaders() returned unexpected error: %v", err)
	}
}

func TestValidateRPCHeadersRejectsInvalidJSON(t *testing.T) {
	if err := validateRPCHeaders(`{"X-Access-Token":`); err == nil {
		t.Fatal("validateRPCHeaders() expected error for invalid JSON")
	}
}
