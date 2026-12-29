package uniworld

import (
	"reflect"
	"testing"
)

func TestText(t *testing.T) {
	if got := NormalizeNFC("cafe\u0301"); got != "caf\u00e9" {
		t.Errorf("NormalizeNFC = %q", got)
	}
	if got := ToUppercase("stra\u00dfe"); got != "STRASSE" {
		t.Errorf("ToUppercase = %q", got)
	}
	if got := DisplayWidth("\u4f60\u597d"); got != 4 {
		t.Errorf("DisplayWidth = %d", got)
	}
}

func TestBoundaries(t *testing.T) {
	if got := GraphemeBoundaries("cafe\u0301"); !reflect.DeepEqual(got, []uint32{0, 1, 2, 3}) {
		t.Errorf("GraphemeBoundaries = %v", got)
	}
	if got := WordBoundaries("Hello world"); !reflect.DeepEqual(got, []uint32{0, 5, 6}) {
		t.Errorf("WordBoundaries = %v", got)
	}
}
