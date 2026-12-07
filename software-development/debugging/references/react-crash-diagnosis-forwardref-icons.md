# React Crash Diagnosis: ForwardRef Icons & Conditional Hooks

Common React crash patterns when integrating third-party libraries (especially lucide-react icons) or managing complex component state.

## Pattern 1: ForwardRef Object Rendering as Child

**Symptom:** 
```
Objects are not valid as a React child (found: object with keys {$$typeof, render})
```

**Root cause:** Third-party icon libraries (lucide-react, heroicons, etc.) export components as `forwardRef` objects with shape `{$$typeof: Symbol(react.forward_ref), render: Function}`, not plain functions. Rendering them directly (`{Icon}`) fails because React expects a valid element or primitive.

**Wrong approach:**
```typescript
// ❌ Crashes if Icon is a forwardRef object
<div>{Icon}</div>

// ❌ typeof check misses forwardRef objects
if (typeof Icon === 'function') {
  return <div><Icon /></div>;  // Won't match forwardRef
}
```

**Correct approach:**
```typescript
// ✅ Check for $$typeof property (forwardRef/memo detection)
let iconNode: React.ReactNode;
if (React.isValidElement(icon)) {
  iconNode = icon;
} else if (typeof icon === 'function') {
  iconNode = React.createElement(icon, { className: 'w-5 h-5' });
} else if (icon && typeof icon === 'object' && '$$typeof' in icon) {
  // forwardRef or memo component
  iconNode = React.createElement(icon as any, { className: 'w-5 h-5' });
} else {
  iconNode = null;
}
return <div>{iconNode}</div>;
```

**Diagnostic technique:**
Enhance error boundaries to capture component stack:
```typescript
class MyErrorBoundary extends React.Component<{}, { error: Error | null, stack: string }> {
  componentDidCatch(error: Error, errorInfo: React.ErrorInfo) {
    console.error('Crash:', error, errorInfo.componentStack);
    this.setState({ error, stack: errorInfo.componentStack });
  }
  
  render() {
    if (this.state.error) {
      return (
        <div>
          <p>Error: {this.state.error.message}</p>
          <details open>
            <summary>Component Stack</summary>
            <pre>{this.state.stack}</pre>
          </details>
        </div>
      );
    }
    return this.props.children;
  }
}
```

The component stack tells you WHICH component crashed (e.g., `at SummaryCard (...DashboardPage.tsx:128:24)`), narrowing down the search dramatically.

---

## Pattern 2: Conditional Hook Violation

**Symptom:**
```
TypeError: Cannot read properties of undefined (reading 'length')
at areHookInputsEqual (chunk-XXXX.js:...)
at updateMemo (...)
```

**Root cause:** Calling a hook conditionally violates React's Rules of Hooks. When the condition flips between renders, the hook count changes → internal state corruption.

**Wrong approach:**
```typescript
// ❌ Conditional hook call
const hasPermission = currentProject 
  ? useAppStore((s) => s.checkAccess(currentProject.id)) 
  : true;

// Why it breaks:
// - Render 1: currentProject exists → calls useAppStore (hook #N)
// - Render 2: currentProject=null → skips hook → React thinks fewer hooks ran
// - Crash in reconciliation
```

**Correct approach:**
```typescript
// ✅ Always call the hook, compute result safely
const checkAccessFn = useAppStore((s) => s.checkAccess);  // Always called
const hasPermission = currentProject && checkAccessFn 
  ? checkAccessFn(currentProject.id) 
  : true;
```

**Detection heuristic:**
Search for ternary expressions wrapping hook calls:
```bash
grep -rn '? use[A-Z]' *.tsx src/**/*.tsx
```
Any match is suspect. Refactor to hoist the hook call unconditionally.

---

## Pattern 3: Route Mapping Fallthrough

**Symptom:** Navigating to `/pipelines/:id` shows Dashboard instead of detail view.

**Root cause:** View resolver maps pathname to view name, but render switch has no case for that view → falls through to default.

**Example bug:**
```typescript
// View resolution
if (pathname.startsWith('/pipelines/')) {
  view = 'pipeline-detail';  // Sets view correctly
}

// Render switch
switch(view) {
  case 'pipeline-dashboard': return <PipelineDashboard />;
  // MISSING: case 'pipeline-detail': ...
  default: return <DashboardPage />;  // ← Falls here!
}
```

**Fix:** Ensure every mapped view has a corresponding render case:
```typescript
switch(view) {
  case 'pipeline-dashboard': return <PipelineDashboard />;
  case 'pipeline-detail': return <PipelineDetailView />;  // Add this
  default: return <DashboardPage />;
}
```

**Diagnostic:** Add logging in the default case:
```typescript
default: {
  console.warn('Unhandled view:', view, 'from path:', location.pathname);
  return <DashboardPage />;
}
```

---

## Diagnostic Workflow for Unknown React Crashes

When facing "Objects are not valid as React child" or similar cryptic errors:

1. **Enable detailed error boundary logging** — capture `componentStack` from `componentDidCatch`
2. **Identify the crashing component** — component stack pinpoints exact file:line
3. **Inspect what's being rendered** — look for:
   - Direct rendering of imported components/icons (`{Icon}`, `{Component}`)
   - Arrays/objects passed as children without `.map()`
   - Undefined values accessed with `.length`, `.map()`, etc.
4. **Check for conditional hooks** — grep for `? use` patterns
5. **Verify route/view mappings** — ensure all resolved views have render cases

**Tool-assisted diagnosis:**
```bash
# Find potential forwardRef renders
rg -n '\{[A-Z][a-zA-Z]+\}' --glob '*.tsx' | rg -v '<|=>|import'

# Find conditional hooks
rg -n '\? use[A-Z]' --glob '*.tsx'

# Find missing route cases (manual review)
grep -A 20 'switch.*view' App.tsx
```

---

## Prevention Checklist

Before committing React code:

- [ ] Icons/components from libs tested in isolation (not just assumed to work)
- [ ] No conditional hook calls (hoist all hooks to top level)
- [ ] All exported icon constants exist in mapping objects
- [ ] Error boundaries log component stacks (development mode)
- [ ] Route/view mappings exhaustive (every resolved view has render case)
- [ ] Default fallback logs warnings (catches unmapped views early)

---

## Real Example: IacGenie Platform Fixes

This session encountered all three patterns simultaneously:

1. **ForwardRef crash**: `SummaryCard` rendered `{icon}` where `icon={ICONS.GENERATOR}` (a lucide forwardRef object). Fixed by adding `$$typeof` detection.

2. **Conditional hook**: `PipelineDetailView` had `currentProject ? useAppStore(...) : true`. Crashed in `areHookInputsEqual` when `currentProject` toggled. Fixed by hoisting hook call.

3. **Route fallthrough**: `/pipelines/:id` resolved to `'pipeline-detail'` view but render switch lacked that case → showed Dashboard. Fixed by adding explicit case.

All three caused blank/error pages preventing end-to-end pipeline demonstration. Each required surgical fixes identified via enhanced error boundary logging.