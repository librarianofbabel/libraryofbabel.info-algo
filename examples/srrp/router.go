// Standalone SRRP prefix subset for the read-only Babel example.
package main

import (
	"fmt"
	"os"
	"strings"
)

func main() {
	if len(os.Args) != 2 {
		os.Exit(2)
	}
	target := os.Args[1]
	if len(target) != 81 || strings.Trim(target, "0123456789ABCDEFGHIJKLMNOPQ") != "" {
		os.Exit(2)
	}
	table := map[string]string{
		strings.Repeat("0", 26) + "1": "babel",
		strings.Repeat("0", 26) + "2": "invariantdb",
	}
	next, ok := table[target[:27]]
	if !ok {
		os.Exit(3)
	}
	fmt.Print(next)
}
