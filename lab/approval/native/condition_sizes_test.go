package approval

import (
	"context"
	"encoding/json"
	"errors"
	"strings"
	"testing"
)

func TestCompactLimit(t *testing.T) {
	var cases []struct {
		Token          string
		Count, Padding int
		Valid          bool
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
