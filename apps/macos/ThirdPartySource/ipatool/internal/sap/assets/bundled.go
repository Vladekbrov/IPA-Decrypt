package assets

import (
	"archive/zip"
	"context"
	"errors"
	"fmt"
	"io/fs"
	"os"
	"path/filepath"
	"strings"
)

// ConfigureBundledDirectory selects an immutable, verified resource directory.
// It must be configured before the first Load. No HOME, cache, temporary files,
// remote restore image or environment-variable override is used on this path.
func ConfigureBundledDirectory(directory string) error {
	return defaultLoader.configureBundledDirectory(directory)
}

func (l *bundleLoader) configureBundledDirectory(directory string) error {
	if !filepath.IsAbs(directory) {
		return errors.New("bundled Apple assets path")
	}
	directory = filepath.Clean(directory)
	l.gate <- struct{}{}
	defer func() { <-l.gate }()
	if l.bundledDirectory == directory {
		return nil
	}
	if l.bundledDirectory != "" || l.installed != nil {
		return errors.New("bundled Apple assets configuration")
	}
	l.bundledDirectory = directory
	l.resolve = func(ctx context.Context) (Bundle, error) {
		if err := ctx.Err(); err != nil {
			return Bundle{}, err
		}
		bundle, err := readBundledArchive(ctx, directory)
		if err != nil {
			kind := "read"
			switch {
			case errors.Is(err, fs.ErrNotExist):
				kind = "missing"
			case errors.Is(err, fs.ErrPermission):
				kind = "permission"
			case strings.Contains(err.Error(), "integrity") || strings.Contains(err.Error(), "digest") || strings.Contains(err.Error(), "size") || strings.Contains(err.Error(), "hash"):
				kind = "integrity"
			}
			return Bundle{}, fmt.Errorf("bundled Apple assets %s: %w", kind, err)
		}
		return bundle, nil
	}
	return nil
}

// The archive is opaque resource data: signing and Xcode must not rewrite its
// macOS Mach-O members. All seven members are size/hash checked before use.
func readBundledArchive(ctx context.Context, path string) (Bundle, error) {
	file, err := os.Open(path)
	if err != nil {
		return Bundle{}, err
	}
	defer file.Close()
	info, err := file.Stat()
	if err != nil {
		return Bundle{}, err
	}
	if info.Size() <= 0 || info.Size() > 128*1024*1024 {
		return Bundle{}, errors.New("invalid archive size")
	}
	archive, err := zip.NewReader(file, info.Size())
	if err != nil {
		return Bundle{}, err
	}
	if len(archive.File) != len(requiredFiles) {
		return Bundle{}, errors.New("asset archive integrity: unexpected members")
	}
	members := make(map[string]*zip.File, len(archive.File))
	for _, member := range archive.File {
		if members[member.Name] != nil || !member.Mode().IsRegular() {
			return Bundle{}, errors.New("asset archive integrity: duplicate or nonregular member")
		}
		members[member.Name] = member
	}
	files := make(map[string][]byte, len(requiredFiles))
	for _, spec := range requiredFiles {
		if err = ctx.Err(); err != nil {
			return Bundle{}, err
		}
		member := members[spec.name]
		if member == nil {
			return Bundle{}, errors.New("asset archive integrity: missing member")
		}
		if member.UncompressedSize64 != uint64(spec.size) {
			return Bundle{}, errors.New("asset archive size mismatch")
		}
		input, err := member.Open()
		if err != nil {
			return Bundle{}, err
		}
		data, err := readAssetReader(input, spec.size, &spec)
		_ = input.Close()
		if err != nil {
			return Bundle{}, err
		}
		files[spec.name] = data
	}
	return bundleFrom(files), nil
}
