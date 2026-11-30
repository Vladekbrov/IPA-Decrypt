package assets

import (
	"context"
	"strings"
	"testing"
)

func TestBundledDirectoryIsolation(t *testing.T) {
	l := bundleLoader{gate: make(chan struct{}, 1), resolve: func(context.Context) (Bundle, error) { t.Fatal("remote resolver must not run"); return Bundle{}, nil }}
	if err := l.configureBundledDirectory("relative"); err == nil {
		t.Fatal("accepted relative resource path")
	}
	directory := t.TempDir() + "/AppleStoreAssets.zip"
	t.Setenv("HOME", "/unavailable-host-container")
	t.Setenv("TMPDIR", "/unavailable-host-container/tmp")
	if err := l.configureBundledDirectory(directory); err != nil {
		t.Fatal(err)
	}
	if err := l.configureBundledDirectory(directory); err != nil {
		t.Fatal("same configuration must be idempotent", err)
	}
	if _, err := l.load(context.Background()); err == nil || !strings.Contains(err.Error(), "bundled Apple assets missing") {
		t.Fatalf("missing resource: %v", err)
	}
	if err := l.configureBundledDirectory(t.TempDir()); err == nil {
		t.Fatal("accepted changing resource root")
	}
}
