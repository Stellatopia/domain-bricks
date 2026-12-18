package approval

import (
	"context"
	"encoding/json"
	"errors"
	"testing"
)

func TestLiteralScalar(t *testing.T) {
	var cases [][]json.RawMessage
	if err := json.Unmarshal(fixture(t, "unicode_cases"), &cases); err != nil {
		t.Fatal(err)
	}
	for i, row := range cases {
		var token, fact string
		var valid bool
		if json.Unmarshal(row[0], &token) != nil || json.Unmarshal(row[1], &fact) != nil || json.Unmarshal(row[2], &valid) != nil {
			t.Fatal("invalid fixture")
		}
		for _, op := range []string{"eq", "ne"} {
			raw := []byte(`{"id":"review","revision":1,"states":["submitted","approved"],"initial":"submitted","edges":[{"from":"submitted","trigger":"review","to":"approved","condition":{"left":"resource.tag","op":"` + op + `","right":{"literal":"` + token + `"}}}]}`)
			got, err := Evaluate(context.Background(), raw, "submitted", "review", map[string]any{"resource.tag": fact})
			if valid && op == "eq" {
				if err != nil || got != (Result{"approved", 1}) {
					t.Errorf("%d %s: %v %v", i, op, got, err)
				}
			} else {
				want := condition
				if valid {
					want = Refusal("no_transition")
				}
				if !errors.Is(err, want) || got != (Result{}) {
					t.Errorf("%d %s: %v %v", i, op, got, err)
				}
			}
		}
	}
}
