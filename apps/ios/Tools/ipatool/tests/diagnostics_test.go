package main

import (
	"errors"
	"strings"
	"testing"
)

func TestSAPFailureStages(t *testing.T) {
	cases := []struct{ source, stage string }{
		{"failed to initialize SAP action signer: load Apple SAP assets: unavailable", "sap-assets"},
		{"create SAP signer: start Apple SAP runtime: failed", "sap-runtime"},
		{"initialize Apple SAP session: failed", "sap-initialize"},
		{"fetch SAP certificate: connection failed", "sap-certificate"},
		{"Apple plist is missing sign-sap-setup-cert", "sap-certificate"},
		{"create SAP setup message: failed", "sap-exchange"},
		{"complete SAP setup: failed", "sap-setup"},
		{"sign Apple request: failed", "sap-sign"},
		{"create SAP signer: unknown failure", "sap"},
	}
	for _, c := range cases {
		reason, code := classify("login", errors.New(c.source+" email=private@example.com token=SECRET"))
		if reason != "sap" || code != "login/"+c.stage {
			t.Fatalf("stage %s: %s %s", c.stage, reason, code)
		}
		if strings.Contains(code, "SECRET") || strings.Contains(code, "private") {
			t.Fatal("raw error leaked")
		}
	}
	reason, code := classify("login", errors.New("fetch SAP certificate: HTTP 503 token=SECRET"))
	if reason != "sap" || code != "login/sap-certificate HTTP 503" {
		t.Fatalf("numeric status: %s %s", reason, code)
	}
}

func TestBundledAssetFailureStages(t *testing.T) {
	for _, kind := range []string{"path", "configuration", "missing", "permission", "integrity", "read"} {
		reason, code := classify("login", errors.New("load anisette assets: bundled Apple assets "+kind+": private/path token=SECRET"))
		if reason != "bundled-assets" || code != "login/assets-bundle-"+kind {
			t.Fatalf("unexpected redacted result: %s %s", reason, code)
		}
	}
}
