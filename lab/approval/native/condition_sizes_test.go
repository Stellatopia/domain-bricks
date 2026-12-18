package approval

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"
)

func TestReceivedLimit(t *testing.T) {
	var cases []struct {
		Token                    string
		Count, Padding, Internal int
		Valid                    bool
	}
	if err := json.Unmarshal(fixture(t, "condition_sizes"), &cases); err != nil {
		t.Fatal(err)
	}
	for i, tc := range cases {
		encoded := strings.Repeat(tc.Token, tc.Count) + strings.Repeat("x", tc.Padding)
		var value string
		if err := json.Unmarshal([]byte("\""+encoded+"\""), &value); err != nil {
			t.Fatal(err)
		}
		raw := []byte(`{"id":"review","revision":1,"states":["submitted","approved"],"initial":"submitted","edges":[{"from":"submitted","trigger":"review","to":"approved","condition":{"left":"resource.tag","op":"eq","right":{"literal":"` + encoded + `"}}}]}`)
		wire := strings.Replace(string(raw), `"condition":{`, `"condition":   {`+strings.Repeat(" ", tc.Internal), 1)
		raw = []byte(strings.Replace(wire, "}}}]}", "}}    }]}", 1))
		got, err := Evaluate(context.Background(), raw, "submitted", "review", map[string]any{"resource.tag": value})
		if tc.Valid {
			if err != nil || got != (Result{"approved", 1}) {
				t.Errorf("case %d: %v %v", i, got, err)
			}
		} else if !errors.Is(err, condition) || got != (Result{}) {
			t.Errorf("case %d: %v %v", i, got, err)
		}
	}
}

func TestRevisionLimits(t *testing.T) {
	var cases [][]json.RawMessage
	if err := json.Unmarshal(fixture(t, "revision_cases"), &cases); err != nil {
		t.Fatal(err)
	}
	for _, row := range cases {
		var num string
		var valid bool
		if json.Unmarshal(row[0], &num) != nil || json.Unmarshal(row[1], &valid) != nil {
			t.Fatal("invalid fixture")
		}
		raw := []byte(strings.Replace(string(fixture(t, "review")), "\"revision\": 1", "\"revision\": "+num, 1))
		initial, ie := Initialize(raw)
		applied, ae := Evaluate(context.Background(), raw, "submitted", "review", map[string]any{"resource.score": 80})
		if valid {
			rev, err := json.Number(num).Int64()
			if err != nil || ie != nil || ae != nil || initial != (Result{"draft", rev}) || applied != (Result{"approved", rev}) {
				t.Errorf("revision %s: %v %v %v %v", num, initial, ie, applied, ae)
			}
		} else if !errors.Is(ie, definition) || !errors.Is(ae, definition) || initial != (Result{}) || applied != (Result{}) {
			t.Errorf("revision %s: %v %v %v %v", num, initial, ie, applied, ae)
		}
	}
}
