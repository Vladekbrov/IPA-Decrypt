// Prepare fixed native resources at build time without account authentication.
package main

import (
	"context"
	"flag"
	"fmt"
	"github.com/majd/ipatool/v2/internal/sap/assets"
	"os"
	"path/filepath"
	"time"
)

func main() {
	output := flag.String("output", "", "destination for the verified compact v5 asset profile")
	bundlePath := flag.String("bundle", "", "verify a prepared bundle instead of resolving the build cache")
	flag.Parse()
	if *output == "" {
		fmt.Fprintln(os.Stderr, "--output is required")
		os.Exit(2)
	}
	ctx, cancel := context.WithTimeout(context.Background(), 15*time.Minute)
	defer cancel()
	if *bundlePath != "" {
		if err := assets.ConfigureBundledDirectory(*bundlePath); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
	bundle, err := assets.Load(ctx)
	if err != nil {
		fmt.Fprintln(os.Stderr, "Prepare native resources:", err)
		os.Exit(1)
	}
	if err = os.MkdirAll(*output, 0700); err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(1)
	}
	for name, data := range map[string][]byte{"AppleMediaServices": bundle.AppleMediaServices, "commerce": bundle.Commerce, "adid": bundle.ADID, "CoreFP": bundle.CoreFP, "CoreFP.icxs": bundle.CoreFPICXS, "fairplayd": bundle.FairPlayD, "FairPlayIOKit": bundle.FairPlayKext} {
		if err = os.WriteFile(filepath.Join(*output, name), data, 0600); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(1)
		}
	}
	fmt.Println("Prepared 7 native Apple resources; verify with scripts/prepare-store-assets.py before packaging")
}
