# User Interface


Relevant source files

The following files were used as context for generating this wiki page:

- [amd/build/slides_manager.min.js](amd/build/slides_manager.min.js)
- [amd/build/slides_manager.min.js.map](amd/build/slides_manager.min.js.map)
- [styles.css](styles.css)





## Purpose and Scope

This document describes the front-end architecture of the ClassEngage plugin, including its design system, component library, and client-side enhancement strategy. The UI layer provides a clean, professional interface for both instructors and students during live quiz sessions and post-session analytics review.

For detailed information about specific styling components and CSS architecture, see [Styling System](#6.1). For JavaScript modules and interactive behaviors, see [Client-Side Components](#6.2). For analytics visualization specifics, see [Analytics Dashboard](#4.1).

---

## Front-End Architecture

The ClassEngage UI employs a layered architecture combining server-rendered HTML with progressive JavaScript enhancement. The system integrates with Moodle's existing Bootstrap 4 framework while maintaining a distinct visual identity through CSS custom properties.

### Technology Stack

```mermaid
graph TB
    subgraph "Server Layer"
        PHP["PHP Renderers(analytics_renderer)"]
        Mustache["Mustache Templates"]
    end
    
    subgraph "Client Layer"
        HTML["Server-Rendered HTML"]
        Bootstrap["Bootstrap 4 CSS(Moodle Core)"]
        CustomCSS["styles.css(Custom Properties)"]
        jQuery["jQuery(Moodle Core)"]
        ChartsJS["Chart.js(Visualizations)"]
        CustomJS["slides_manager.jsanalytics_charts.js"]
    end
    
    subgraph "User Experience"
        StaticUI["Static Content(No JS Required)"]
        EnhancedUI["Enhanced Interactions(JS Progressive)"]
    end
    
    PHP --> HTML
    Mustache --> HTML
    
    HTML --> StaticUI
    Bootstrap --> StaticUI
    CustomCSS --> StaticUI
    
    jQuery --> EnhancedUI
    ChartsJS --> EnhancedUI
    CustomJS --> EnhancedUI
    
    StaticUI --> EnhancedUI
    CustomCSS --> EnhancedUI
```

**Architecture Pattern**: The system follows progressive enhancement principles. Core functionality (viewing slides, reading analytics) works without JavaScript. Interactive features (bulk selection, live filtering, chart interactions) enhance the experience when JavaScript is available.

Sources: [styles.css:1-8](), Diagram 4 from high-level architecture

---

## Design System

### CSS Custom Properties

The design system is built on CSS custom properties (CSS variables) scoped to the `.mod-classengage` class. This provides consistent theming while avoiding conflicts with Moodle's global styles.

```mermaid
graph LR
    Root[".mod-classengage"]
    
    subgraph "Color Palette"
        Primary["--ce-primary: #4a90a4--ce-primary-light--ce-primary-dark"]
        Status["--ce-success: #5cb85c--ce-danger: #d9534f--ce-warning: #f0ad4e--ce-info: #5bc0de"]
        Neutral["--ce-gray-50 through--ce-gray-900(9 shades)"]
    end
    
    subgraph "Spacing Scale"
        Space["--ce-space-xs: 0.5rem--ce-space-sm: 0.75rem--ce-space-md: 1.25rem--ce-space-lg: 2rem--ce-space-xl: 3rem"]
    end
    
    subgraph "Visual Effects"
        Effects["--ce-radius-sm/md/lg--ce-shadow-sm/md/lg--ce-transition"]
    end
    
    Root --> Primary
    Root --> Status
    Root --> Neutral
    Root --> Space
    Root --> Effects
    
    Primary -.-> Components["Buttons, Badges,Cards, etc."]
    Status -.-> Components
    Neutral -.-> Components
    Space -.-> Components
    Effects -.-> Components
```

**Token Structure**: All design tokens follow the `--ce-*` naming convention. The color palette includes primary brand colors (`--ce-primary`), status indicators (`--ce-success`, `--ce-danger`, `--ce-warning`, `--ce-info`), and a comprehensive neutral gray scale (`--ce-gray-50` through `--ce-gray-900`).

**Spacing System**: Five-tier spacing scale (`xs`, `sm`, `md`, `lg`, `xl`) provides consistent rhythm. Values are generous (e.g., `--ce-space-lg: 2rem`) to achieve the design goal of a "spacious, professional" interface.

Sources: [styles.css:14-61]()

---

## Component Library

The UI provides a comprehensive set of reusable components, all styled consistently through the design token system.

### Core UI Components

| Component | CSS Class | Key Variants | Usage Context |
|-----------|-----------|--------------|---------------|
| **Cards** | `.card` | `.border-primary`, `.border-success`, `.border-danger` | Content containers, status displays |
| **Buttons** | `.btn` | `.btn-primary`, `.btn-success`, `.btn-danger`, `.btn-outline-*` | Actions, submissions |
| **Badges** | `.badge` | `.badge-success`, `.badge-warning`, `.badge-danger`, `.badge-info` | Status indicators, counts |
| **Progress Bars** | `.progress` | `.progress-bar.bg-*` | Loading states, completion tracking |
| **Tables** | `.table` | `.table-hover`, `.table-success`, `.table-at-risk` | Data display, performance lists |
| **Alerts** | `.alert-*` | `.alert-info`, `.alert-success`, `.alert-warning`, `.alert-danger` | User feedback, notifications |

### Specialized Analytics Components

```mermaid
graph TB
    subgraph "Analytics UI Components"
        Tabs["analytics-tab-navigationTab switching interface"]
        Cards["analytics-cardMetric containers"]
        Metrics["analytics-metricLabel-value pairs"]
        Charts["chart-containerVisualization wrapper"]
        Filters["analytics-filter-toolbarSticky filter controls"]
        
        Indicators["Engagement Indicators.engagement-indicator.comprehension-indicator"]
        Difficulty["Difficulty Badges.difficulty-badge"]
        Recommendations["Recommendation Cards.recommendation-card"]
        Trends["Trend Indicators.trend-positive/negative"]
    end
    
    Tabs --> Cards
    Cards --> Metrics
    Cards --> Charts
    Filters --> Cards
    
    Cards --> Indicators
    Cards --> Difficulty
    Cards --> Recommendations
    Cards --> Trends
```

**Analytics-Specific Components**: The `.analytics-tab-navigation` provides a three-tab interface (Simple/Advanced/Performance) with active state styling. Each `.analytics-card` can contain multiple `.analytics-metric` rows displaying label-value pairs. The `.chart-container` wraps Chart.js canvases with consistent 350px height and responsive behavior.

**Status Visualization**: Engagement and comprehension levels are shown using `.engagement-indicator` and `.comprehension-indicator` classes with `.high`, `.moderate`, or `.low` modifiers. These apply semantic colors from the design token system: green for high/strong, orange for moderate/partial, red for low/weak.

Sources: [styles.css:79-137](), [styles.css:341-444](), [styles.css:451-597]()

---

## JavaScript Enhancement Strategy

JavaScript modules progressively enhance the interface with interactive behaviors. All enhancements degrade gracefully when JavaScript is unavailable.

### Module Architecture

```mermaid
graph LR
    subgraph "AMD Module System"
        Define["define() wrapper(Moodle AMD)"]
    end
    
    subgraph "Core Dependencies"
        jQuery["jquery"]
        Ajax["core/ajax"]
        Notification["core/notification"]
        Str["core/str"]
    end
    
    subgraph "Custom Modules"
        SlidesManager["slides_manager.jsBulk operationsSearch & filterPreview modal"]
        AnalyticsCharts["analytics_charts.jsChart.js initializationInteractive visualizations"]
    end
    
    Define --> jQuery
    Define --> Ajax
    Define --> Notification
    Define --> Str
    
    jQuery --> SlidesManager
    Ajax --> SlidesManager
    Notification --> SlidesManager
    Str --> SlidesManager
    
    jQuery --> AnalyticsCharts
    Str --> AnalyticsCharts
```

**AMD Pattern**: All JavaScript follows Moodle's AMD (Asynchronous Module Definition) pattern. Modules are defined in `amd/src/*.js`, compiled to `amd/build/*.min.js`, and loaded asynchronously by Moodle's JavaScript loader.

**Dependency Injection**: Modules declare dependencies (`jquery`, `core/ajax`, `core/notification`, `core/str`) which are injected at initialization. This ensures compatibility with Moodle's module loading system.

Sources: [amd/build/slides_manager.min.js:1-9](), Diagram 1 and 5 from high-level architecture

### Interaction Patterns

The `slides_manager` module implements several distinct interaction patterns:

| Feature | Implementation | User Experience |
|---------|----------------|-----------------|
| **Bulk Selection** | `initBulkSelection()` | Select multiple slides, show toolbar, enable batch delete |
| **Live Search** | `initSearch()` with 300ms debounce | Filter slides by title/filename, show "no results" message |
| **Status Filter** | `initStatusFilter()` | Show/hide slides by status (uploaded/processing/ready) |
| **View Toggle** | `initViewToggle()` | Switch between grid/list layouts, persist to localStorage |
| **Preview Modal** | `initPreviewModal()` | AJAX load slide preview into modal dialog |
| **Keyboard Shortcuts** | `initKeyboardShortcuts()` | Ctrl+F (search), Ctrl+A (select all), Esc (cancel) |

**State Management**: Selection state is tracked through checkbox checked properties and `.selected` classes on `.slide-item` elements. The `updateBulkSelection()` function synchronizes UI state, showing/hiding the bulk toolbar and updating the selected count display.

**Debouncing**: Search input uses a 300ms debounce timeout to avoid excessive DOM manipulation during typing. The timeout is cleared and reset on each keystroke, only executing the filter logic after typing pauses.

**Localization**: All user-facing strings are fetched via `Str.get_string()` to support Moodle's multi-language capabilities. Promises are used to handle asynchronous string loading before displaying messages.

Sources: [amd/build/slides_manager.min.js.map:1-1]() (see source mapping for line references)

---

## Responsive Design

The UI adapts to different screen sizes through three primary breakpoints, following Bootstrap's responsive grid system while adding custom adaptations.

### Breakpoint Strategy

```mermaid
graph LR
    Desktop["Desktop> 992pxFull features"]
    Tablet["Tablet768px - 992pxAdjusted metrics"]
    Mobile["MobileStacked layout"]
    Small["Small MobileCompact UI"]
    
    Desktop -->|"Reduce font sizes"| Tablet
    Tablet -->|"Stack tabs vertically"| Mobile
    Mobile -->|"Minimize padding"| Small
```

**Desktop (> 992px)**: Full-featured layout with side-by-side cards, horizontal tab navigation, and standard sizing.

**Tablet (768px - 992px)**: Status card values reduce from 2.25rem to 1.75rem font size. Analytics metric values scale down proportionally. Grid layouts maintain multi-column structure.

**Mobile ( 992px) | Horizontal | 350px | Auto-fit (min 280px) | 2rem (`--ce-space-lg`) |
| Tablet (768-992px) | Horizontal | 350px | Auto-fit (min 280px) | 1.25rem (`--ce-space-md`) |
| Mobile ((English, etc.)"]
    RTL["RTL Languages(Arabic, Hebrew, etc.)"]
    
    subgraph "LTR Styling"
        LTRBorder["Cards: 3px left border"]
        LTRIcon["Icons: margin-right"]
        LTRSort["Sort indicator: right position"]
    end
    
    subgraph "RTL Styling"
        RTLBorder["Cards: 3px right border"]
        RTLIcon["Icons: margin-left"]
        RTLSort["Sort indicator: left position"]
    end
    
    LTR --> LTRBorder
    LTR --> LTRIcon
    LTR --> LTRSort
    
    RTL --> RTLBorder
    RTL --> RTLIcon
    RTL --> RTLSort
```

**Directional Properties**: All spacing properties that depend on text direction are explicitly overridden. For example, `.sort-indicator` moves from `right: var(--ce-space-sm)` to `left: var(--ce-space-sm)` in RTL mode. Similarly, icon margins flip from `margin-right` to `margin-left`.

**Border Accent**: Status cards with left border accents (`.border-primary`, `.border-success`, etc.) flip to right border accents in RTL mode. The border width transitions from `border-left-width: 3px` to `border-right-width: 3px`.

Sources: [styles.css:1087-1140]()

---

## Print Styles

The interface includes print-optimized styles that produce clean, readable printouts of analytics reports.

**Print Adaptations**:
- Tab navigation is hidden (`.analytics-tab-navigation { display: none }`)
- All tab content becomes visible (`.analytics-tab-content { display: block !important }`)
- Box shadows are removed for cleaner printing
- Page break rules prevent cards and charts from splitting across pages (`page-break-inside: avoid`)
- All action buttons are hidden since they're non-functional in print

Sources: [styles.css:1240-1263]()

---

## Integration Points with Moodle

The ClassEngage UI integrates with Moodle's front-end ecosystem while maintaining visual distinction.

### Moodle Framework Dependencies

```mermaid
graph TB
    subgraph "Moodle Core"
        Bootstrap["Bootstrap 4 Grid System"]
        FontAwesome["Font Awesome Icons"]
        MoodleAMD["AMD Module Loader"]
        MoodleCSS["Moodle Base Styles"]
    end
    
    subgraph "ClassEngage UI"
        CustomCSS["styles.cssCustom Properties"]
        CustomJS["slides_manager.jsanalytics_charts.js"]
    end
    
    subgraph "Rendering Layer"
        HTML["HTML Output"]
    end
    
    Bootstrap --> HTML
    FontAwesome --> HTML
    MoodleCSS --> HTML
    
    CustomCSS --> HTML
    MoodleAMD --> CustomJS
    CustomJS --> HTML
```

**Grid System**: ClassEngage uses Bootstrap's responsive grid classes (`.row`, `.col-md-6`, `.col-12`, etc.) for layout structure. This ensures consistency with the rest of Moodle while allowing custom styling through the `.mod-classengage` scope.

**Icon Library**: Font Awesome icons (`.fa`, `.fa-*` classes) are used throughout for visual indicators. The plugin relies on Moodle's bundled Font Awesome rather than including its own copy.

**Module Loading**: JavaScript modules use Moodle's AMD loader, ensuring proper load order and dependency resolution. The `require()` function in PHP templates initializes modules with appropriate context IDs and configuration.

Sources: [styles.css:1-8](), Diagram 4 from high-level architecture

---

## Summary

The ClassEngage user interface implements a professional, accessible, and responsive design system built on CSS custom properties and progressive JavaScript enhancement. The component library provides consistent styling across analytics dashboards, slide management interfaces, and live quiz controls. Accessibility features including keyboard navigation, screen reader support, high contrast mode, and reduced motion ensure the interface is usable by all students and instructors. RTL language support and print styles extend usability to diverse contexts and output formats.