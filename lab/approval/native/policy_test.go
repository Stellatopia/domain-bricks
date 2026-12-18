package approval

import (
	"bytes"
	"context"
	"encoding/json"
	"errors"
	"os"
	"strings"
	"sync"
	"testing"
)

func fixture(t *testing.T, file string) []byte {
	t.Helper()
	b, err := os.ReadFile("../" + file + ".json")
	if err != nil {
		t.Fatal(err)
	}
	return b
}

func TestVectors(t *testing.T) {
	raw := fixture(t, "review")
	first, e := Initialize(raw)
	if e != nil || first != (Result{"draft", 1}) {
		t.Fatal(first, e)
	}
	var cases [][]json.RawMessage
	if err := json.Unmarshal(fixture(t, "vectors"), &cases); err != nil {
		t.Fatal(err)
	}
	for i, c := range cases {
		var state, trigger, want, code string
		var facts map[string]any
		for j, dst := range []any{&state, &trigger, &facts, &want, &code} {
			d := json.NewDecoder(bytes.NewReader(c[j]))
			d.UseNumber()
			if err := d.Decode(dst); err != nil {
				t.Fatal(err)
			}
		}
		got, err := Evaluate(context.Background(), raw, state, trigger, facts)
		if code != "" {
			if !errors.Is(err, Refusal(code)) || got != (Result{}) {
				t.Errorf("%d: %v %v", i, got, err)
			}
		} else if err != nil || got != (Result{want, 1}) {
			t.Errorf("%d: %v %v", i, got, err)
		}
	}
	if !bytes.Equal(raw, fixture(t, "review")) {
		t.Fatal("changed definition")
	}
}

func TestConcurrentRevisions(t *testing.T) {
	v1 := fixture(t, "review")
	v2 := bytes.ReplaceAll(bytes.ReplaceAll(v1, []byte(`"revision": 1`), []byte(`"revision": 2`)), []byte(":80"), []byte(":90"))
	facts := map[string]any{"resource.score": 80}
	ctx, cancel := context.WithCancel(context.Background())
	cancel()
	if got, err := Evaluate(ctx, v1, "submitted", "review", facts); !errors.Is(err, context.Canceled) || got != (Result{}) {
		t.Fatal(got, err)
	}
	var wg sync.WaitGroup
	for i := range 40 {
		wg.Add(1)
		go func() {
			defer wg.Done()
			raw, want := v1, Result{"approved", 1}
			if i%2 == 1 {
				raw, want = v2, Result{"rejected", 2}
			}
			got, err := Evaluate(context.Background(), raw, "submitted", "review", facts)
			if err != nil || got != want {
				t.Errorf("%v %v", got, err)
			}
		}()
	}
	wg.Wait()
	if facts["resource.score"] != 80 {
		t.Fatal("changed facts")
	}
}

func TestConflicts(t *testing.T) {
	base := string(fixture(t, "review"))
	for _, c := range []struct{ old, new, code string }{
		{`"lt"`, `"ge"`, "ambiguous"},
		{`"lt"`, `"eval"`, "invalid_condition"},
		{`"lt"`, `"lt","op":"lt"`, "invalid_condition"},
		{`"lt"`, `"lt","extra":true`, "invalid_condition"},
		{`"literal":80`, `"literal":true`, "invalid_condition"},
		{`"to":"approved"`, `"to":"unknown"`, "invalid_state"},
		{`"to":"approved"`, `"to":"*"`, "invalid_definition"},
		{`"id": "review"`, `"id":"x","id":"y"`, "invalid_definition"},
	} {
		raw := []byte(strings.ReplaceAll(base, c.old, c.new))
		got, err := Evaluate(context.Background(), raw, "submitted", "review", map[string]any{"resource.score": 80})
		if !errors.Is(err, Refusal(c.code)) || got != (Result{}) {
			t.Errorf("%s => %v %v", c.new, got, err)
		}
	}
}

func TestDecisionOnce(t *testing.T) {
	for _, reverse := range []bool{true, false} {
		var doc map[string]any
		if err := json.Unmarshal(fixture(t, "review"), &doc); err != nil {
			t.Fatal(err)
		}
		edges := doc["edges"].([]any)
		if reverse {
			edges[1], edges[2] = edges[2], edges[1]
		}
		raw, err := json.Marshal(doc)
		if err != nil {
			t.Fatal(err)
		}
		seen := map[string]int{}
		got, err := evaluate(context.Background(), raw, "submitted", "review", map[string]any{"resource.score": 80}, func(c []byte, f map[string]any) (bool, error) {
			seen[string(c)]++
			return matches(c, f)
		})
		if err != nil || got != (Result{"approved", 1}) || len(seen) != 2 {
			t.Fatal(err, got, seen)
		}
		for _, count := range seen {
			if count != 1 {
				t.Fatal(seen)
			}
		}
	}
}

func TestTypedConditions(t *testing.T) {
	for _, v := range []struct {
		op      string
		a, b    any
		want    bool
		invalid bool
	}{
		{"eq", true, true, true, false}, {"ne", false, true, true, false}, {"ne", "a", "a", false, false},
		{"eq", `x"||"*\`, `x"||"*\`, true, false}, {"eq", true, 1, false, true}, {"gt", true, true, false, true},
		{"lt", -1000000, 1000000, true, false}, {"le", 6, 6, true, false}, {"ge", 7, 7, true, false},
		{"gt", 6, 6, false, false}, {"eq", 1.0, 1, false, true}, {"eq", 1, 1000001, false, true},
		{"eq", "a", strings.Repeat("a", 4096), false, true},
	} {
		raw, err := json.Marshal(map[string]any{"left": "resource.key", "op": v.op, "right": map[string]any{"literal": v.b}})
		if err != nil {
			t.Fatal(err)
		}
		got, err := matches(raw, map[string]any{"resource.key": v.a})
		if got != v.want || v.invalid && !errors.Is(err, condition) || !v.invalid && err != nil {
			t.Errorf("%s: %v %v", v.op, got, err)
		}
	}
}
