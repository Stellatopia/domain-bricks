// Package approval evaluates one immutable rule version. The caller owns the
// transaction, trusted facts, authorization, and durable business state.
package approval

import (
	"bytes"
	"context"
	"encoding/json"
	"io"
	"regexp"
	"strconv"
	"strings"
	"unicode"
	"unicode/utf8"

	"github.com/qmuntal/stateless"
)

// Refusal is a stable failure code. No transition is returned on failure.
type Refusal string

func (r Refusal) Error() string { return string(r) }

const (
	definition Refusal = "invalid_definition"
	condition  Refusal = "invalid_condition"
	state      Refusal = "invalid_state"
)

type Result struct {
	State    string
	Revision int64
}
type object map[string]json.RawMessage
type policy struct {
	initial Result
	states  map[string]bool
	edges   []json.RawMessage
}

// Read an object without json.Unmarshal's duplicate-field or case-folding semantics.
func fields(raw []byte, bad Refusal) (object, error) {
	d := json.NewDecoder(bytes.NewReader(raw))
	tok, e := d.Token()
	if e != nil || tok != json.Delim('{') {
		return nil, bad
	}
	m := object{}
	for d.More() {
		key, e := d.Token()
		name, ok := key.(string)
		if e != nil || !ok || m[name] != nil {
			return nil, bad
		}
		var value json.RawMessage
		if d.Decode(&value) != nil {
			return nil, bad
		}
		m[name] = value
	}
	if tok, e = d.Token(); e != nil || tok != json.Delim('}') {
		return nil, bad
	}
	if _, e = d.Token(); e != io.EOF {
		return nil, bad
	}
	return m, nil
}
func text(raw json.RawMessage) string {
	var s string
	if json.Unmarshal(raw, &s) != nil {
		return ""
	}
	return s
}
func name(s string) bool {
	return s != "" && s != "*" && strings.TrimSpace(s) == s && strings.IndexFunc(s, func(r rune) bool { return !unicode.IsPrint(r) }) < 0
}
func load(raw []byte) (policy, error) {
	var p policy
	m, e := fields(raw, definition)
	if e != nil || !utf8.Valid(raw) || len(m) != 5 || !name(text(m["id"])) {
		return p, definition
	}
	var states []string
	if json.Unmarshal(m["revision"], &p.initial.Revision) != nil || p.initial.Revision <= 0 || p.initial.Revision > 2147483647 ||
		json.Unmarshal(m["states"], &states) != nil || states == nil || json.Unmarshal(m["edges"], &p.edges) != nil || p.edges == nil {
		return p, definition
	}
	p.states = make(map[string]bool, len(states))
	for _, s := range states {
		if !name(s) || p.states[s] {
			return p, definition
		}
		p.states[s] = true
	}
	p.initial.State = text(m["initial"])
	if !p.states[p.initial.State] {
		return p, state
	}
	return p, nil
}
func Initialize(raw []byte) (Result, error) {
	p, e := load(raw)
	if e != nil {
		return Result{}, e
	}
	return p.initial, nil
}

var factKey = regexp.MustCompile(`^resource\.[A-Za-z_][A-Za-z_0-9]*$`)

func scalar(x any) (any, error) {
	var n int64
	switch v := x.(type) {
	case bool:
		return v, nil
	case string:
		if utf8.ValidString(v) {
			return v, nil
		}
		return nil, condition
	case int:
		n = int64(v)
	case int64:
		n = v
	case json.Number:
		parsed, e := strconv.ParseInt(string(v), 10, 64)
		if e != nil {
			return nil, condition
		}
		n = parsed
	default:
		return nil, condition
	}
	if n < -1000000 || n > 1000000 {
		return nil, condition
	}
	return n, nil
}

// The JSON syntax is already validated. Check the original escapes before
// encoding/json can silently replace an unpaired surrogate with U+FFFD.
func pairedEscapes(raw []byte) bool {
	for i := 0; i < len(raw); i++ {
		if raw[i] != '\\' {
			continue
		}
		if !bytes.HasPrefix(raw[i:], []byte("\\u")) {
			i++ // Consume an escaped backslash or other short escape.
			continue
		}
		if i+6 > len(raw) {
			return false
		}
		unit, err := strconv.ParseUint(string(raw[i+2:i+6]), 16, 16)
		if err != nil || (unit >= 0xdc00 && unit <= 0xdfff) {
			return false
		}
		if unit >= 0xd800 && unit <= 0xdbff {
			if i+12 > len(raw) || !bytes.HasPrefix(raw[i+6:], []byte("\\u")) {
				return false
			}
			low, err := strconv.ParseUint(string(raw[i+8:i+12]), 16, 16)
			if err != nil || low < 0xdc00 || low > 0xdfff {
				return false
			}
			i += 6
		}
		i += 5
	}
	return true
}

func matches(raw []byte, facts map[string]any) (bool, error) {
	if raw == nil || string(raw) == "null" {
		return true, nil
	}
	if len(raw) > 4096 {
		return false, condition
	}
	c, e := fields(raw, condition)
	key := text(c["left"])
	if e != nil || len(c) != 3 || !factKey.MatchString(key) {
		return false, condition
	}
	rhs, e := fields(c["right"], condition)
	if e != nil || len(rhs) != 1 || !pairedEscapes(rhs["literal"]) {
		return false, condition
	}
	d := json.NewDecoder(bytes.NewReader(rhs["literal"]))
	d.UseNumber()
	var literal any
	if d.Decode(&literal) != nil {
		return false, condition
	}
	a, e := scalar(facts[key])
	if e != nil {
		return false, e
	}
	b, e := scalar(literal)
	if e != nil {
		return false, e
	}
	op := text(c["op"])
	switch v := a.(type) {
	case bool:
		if _, ok := b.(bool); !ok {
			return false, condition
		}
	case string:
		if _, ok := b.(string); !ok {
			return false, condition
		}
	case int64:
		w, ok := b.(int64)
		if !ok {
			return false, condition
		}
		switch op {
		case "lt":
			return v < w, nil
		case "le":
			return v <= w, nil
		case "gt":
			return v > w, nil
		case "ge":
			return v >= w, nil
		}
	}
	switch op {
	case "eq":
		return a == b, nil
	case "ne":
		return a != b, nil
	}
	return false, condition
}

// Evaluate snapshots all eligible conditions once before using a disposable
// native machine. Use json.Decoder.UseNumber for facts decoded from JSON.
func Evaluate(ctx context.Context, raw []byte, current, trigger string, facts map[string]any) (Result, error) {
	return evaluate(ctx, raw, current, trigger, facts, matches)
}
func evaluate(ctx context.Context, raw []byte, current, trigger string, facts map[string]any, check func([]byte, map[string]any) (bool, error)) (Result, error) {
	if err := ctx.Err(); err != nil {
		return Result{}, err
	}
	p, err := load(raw)
	if err != nil {
		return Result{}, err
	}
	if !p.states[current] {
		return Result{}, state
	}
	if !name(trigger) || facts == nil {
		return Result{}, definition
	}
	count, target := 0, ""
	for _, edge := range p.edges {
		if err := ctx.Err(); err != nil {
			return Result{}, err
		}
		row, err := fields(edge, definition)
		from := text(row["from"])
		if err != nil || !name(from) {
			return Result{}, definition
		}
		if from != current {
			continue
		}
		event := text(row["trigger"])
		if !name(event) {
			return Result{}, definition
		}
		if event != trigger {
			continue
		}
		dest := text(row["to"])
		if !name(dest) || !(len(row) == 3 || len(row) == 4 && row["condition"] != nil) {
			return Result{}, definition
		}
		ok, e := check(row["condition"], facts)
		if e != nil {
			return Result{}, e
		}
		if ok {
			count++
			target = dest
		}
	}
	if count == 0 {
		return Result{}, Refusal("no_transition")
	}
	if count > 1 {
		return Result{}, Refusal("ambiguous")
	}
	if !p.states[target] {
		return Result{}, state
	}
	sm := stateless.NewStateMachine(current)
	if target == current {
		sm.Configure(current).PermitReentry("advance")
	} else {
		sm.Configure(current).Permit("advance", target)
	}
	if err = sm.FireCtx(ctx, "advance"); err != nil {
		return Result{}, err
	}
	next, err := sm.State(ctx)
	if err != nil {
		return Result{}, err
	}
	if err := ctx.Err(); err != nil {
		return Result{}, err
	}
	if next != target {
		return Result{}, state
	}
	return Result{target, p.initial.Revision}, nil
}
