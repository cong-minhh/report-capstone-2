# Analytics Dashboard


Relevant source files

The following files were used as context for generating this wiki page:

- [ajax.php](ajax.php)
- [amd/src/analytics_charts.js](amd/src/analytics_charts.js)
- [classes/analytics_engine.php](classes/analytics_engine.php)
- [classes/chart_data_transformer.php](classes/chart_data_transformer.php)
- [classes/output/analytics_renderer.php](classes/output/analytics_renderer.php)
- [db/caches.php](db/caches.php)
- [styles.css](styles.css)





## Purpose and Scope

The Analytics Dashboard provides the user interface for displaying comprehensive analytics data from quiz sessions. This page documents the four-layer architecture that transforms raw response data into interactive visualizations:

1. **Server-side HTML generation** via `analytics_renderer` ([classes/output/analytics_renderer.php]())
2. **Metric calculation** via `analytics_engine` ([classes/analytics_engine.php]())
3. **Data transformation** via `chart_data_transformer` ([classes/chart_data_transformer.php]())
4. **Client-side visualization** via `analytics_charts.js` ([amd/src/analytics_charts.js]())

For details about exporting analytics data, see [Analytics Export](#4.2). For gradebook integration of scores, see [Gradebook Integration](#4.3).

---

## Architecture Overview

The analytics dashboard follows a clear separation of concerns between server-side computation and client-side rendering.

### Component Flow Diagram

```mermaid
graph TB
    subgraph "Data Layer"
        DB[(classengage_responsesclassengage_sessionsclassengage_questions)]
        Cache[response_stats cacheTTL: 2s]
    end
    
    subgraph "Business Logic Layer"
        Engine[analytics_engine20+ metric methods]
        Filter[analytics_filterFiltering logic]
    end
    
    subgraph "Server Rendering Layer"
        Renderer[analytics_rendererHTML generation]
        Transformer[chart_data_transformerChart.js format]
    end
    
    subgraph "Client Layer"
        Browser[Browser]
        ChartsJS[analytics_charts.jsChart.js initialization]
    end
    
    DB -->|Query| Engine
    Engine -->|Store| Cache
    Cache -->|Read| Engine
    
    Engine -->|Metrics| Renderer
    Engine -->|Metrics| Transformer
    Filter -->|Parameters| Engine
    
    Renderer -->|HTML tablescardspanels| Browser
    Transformer -->|JSON data| Browser
    Browser -->|Initialize| ChartsJS
    ChartsJS -->|Render| Browser
```

**Sources:** [classes/output/analytics_renderer.php:1-950](), [classes/analytics_engine.php:1-1480](), [classes/chart_data_transformer.php:1-89](), [amd/src/analytics_charts.js:1-637]()

### Request Processing Flow

```mermaid
sequenceDiagram
    participant User
    participant PHP as analytics.php
    participant Renderer as analytics_renderer
    participant Engine as analytics_engine
    participant Cache as response_stats
    participant DB as Database
    participant Browser
    participant Charts as analytics_charts.js
    
    User->>PHP: Request analytics page
    PHP->>Engine: Create instance
    PHP->>Engine: get_session_summary(sessionid)
    Engine->>Cache: Check cache key
    alt Cache hit
        Cache-->>Engine: Return cached data
    else Cache miss
        Engine->>DB: Query responses
        DB-->>Engine: Return results
        Engine->>Cache: Store for 2s
    end
    Engine-->>PHP: Return metrics
    
    PHP->>Renderer: render_summary_cards(summary, trends)
    Renderer-->>PHP: HTML cards
    
    PHP->>Renderer: render_student_performance_table(students)
    Renderer-->>PHP: HTML table
    
    PHP->>Engine: get_engagement_timeline(sessionid)
    Engine->>Cache: Check cache
    Engine->>DB: Query timeseries
    Engine-->>PHP: Timeline array
    
    PHP->>Transformer: transform_all_chart_data(timeline, difficulty, distribution)
    Transformer-->>PHP: JSON chart data
    
    PHP-->>Browser: Complete HTML page + JSON
    Browser->>Charts: init()
    Charts->>Charts: initEngagementTimeline(timeline)
    Charts->>Charts: initConceptDifficulty(difficulty)
    Charts->>Charts: initParticipationDistribution(distribution)
    Charts-->>Browser: Render charts
```

**Sources:** [classes/output/analytics_renderer.php:49-950](), [classes/analytics_engine.php:32-1480](), [classes/chart_data_transformer.php:34-88](), [amd/src/analytics_charts.js:168-211]()

---

## Server-Side Rendering

The `analytics_renderer` class extends Moodle's `plugin_renderer_base` and provides methods for generating HTML components using `html_writer`.

### Filter Toolbar

The filter toolbar provides controls for narrowing analytics results. The method `render_filter_toolbar()` generates a sticky form with search, score ranges, response time ranges, and pagination controls.

**Key Components:**
- **Name search**: Text input for filtering by student name ([analytics_renderer.php:229-240]())
- **Score range**: Min/max inputs for score percentage ([analytics_renderer.php:242-273]())
- **Response time range**: Min/max inputs for response seconds ([analytics_renderer.php:275-304]())
- **Question filter**: Dropdown to filter by specific question ([analytics_renderer.php:324-338]())
- **Top performers checkbox**: Show only high-scoring students ([analytics_renderer.php:311-321]())
- **Per page selector**: 10/25/50/100 records ([analytics_renderer.php:341-355]())

The toolbar uses the `analytics_filter` class to maintain filter state across requests.

**Sources:** [classes/output/analytics_renderer.php:194-379]()

### Summary Cards

Four summary cards display high-level metrics using `render_summary_cards()`:

| Card | Metric | Color | Additional Display |
|------|--------|-------|-------------------|
| Participation Rate | Percentage of enrolled students who responded | Primary (blue) | None |
| Accuracy Trend | Average score percentage | Success (green) | Trend arrow (↑↓→) with percentage change |
| Response Speed | Average response time in seconds | Info (cyan) | Standard deviation |
| Highest Streak | Maximum consecutive correct answers | Warning (yellow) | None |

The accuracy trend card includes trend indicators calculated by comparing to previous sessions:
- **↑ +X%**: Positive trend (green)
- **↓ -X%**: Negative trend (red)
- **→ 0%**: No change (gray)

**Sources:** [classes/output/analytics_renderer.php:410-470]()

### Student Performance Table

The `render_student_performance_table()` method generates a sortable table with highlighting for at-risk and top-performing students.

**Table Columns:**
1. **Rank**: Student's position ordered by percentage
2. **Student Name**: Full name from user table
3. **Total Responses**: Count of submitted answers
4. **Correct Responses**: Count of correct answers
5. **Score**: Percentage correct
6. **Response Time**: Average response time in seconds

**Row Highlighting:**
- **Green background** (`table-success`): Top performers ([analytics_renderer.php:629-631]())
- **Red background** (`table-danger`): At-risk students ([analytics_renderer.php:632-634]())

**Sortable Headers:**
Each column header is rendered by `render_sortable_header()` which generates links that toggle between ASC and DESC sorting. The current sort column displays an arrow indicator (↑ or ↓).

**Sources:** [classes/output/analytics_renderer.php:597-696]()

### Insights Panels

Two side-by-side panels display student concerns using `render_insights_panel()`:

**At-Risk Students Panel** (red border):
- Students with correctness  2 standard deviations above mean)
- Displays reason: "Low score: X%" or "Slow response: X s"
- Empty state: "No at-risk students identified"

**Missing Participants Panel** (yellow border):
- Enrolled students who submitted zero responses
- Simply lists names without additional detail
- Empty state: "All enrolled students have participated"

**Sources:** [classes/output/analytics_renderer.php:514-577]()

### Pagination Controls

The `render_pagination()` method generates page navigation when results exceed `perpage` setting:

- **Showing text**: "Showing 1-25 of 150 students"
- **Previous/Next buttons**: Disabled when at boundaries
- **Page number buttons**: Shows current page and nearby pages
- **Jump to first/last**: Quick navigation to endpoints

Pagination is skipped if total results fit on one page.

**Sources:** [classes/output/analytics_renderer.php:707-778]()

---

## Analytics Engine

The `analytics_engine` class performs all metric calculations with built-in caching. It contains 20+ public methods organized into functional categories.

### Analytics Engine Architecture

```mermaid
graph LR
    subgraph "analytics_engine"
        Constructor["__construct(classengageid, context)Initialize cache instance"]
        
        subgraph "Real-Time Methods"
            GetCurrent["get_current_question_stats(sessionid)Returns A/B/C/D distribution"]
        end
        
        subgraph "Session Metrics"
            Summary["get_session_summary(sessionid)Returns total_participants, avg_score,completion_rate, avg_response_time"]
            Breakdown["get_question_breakdown(sessionid)Returns per-question stats array"]
        end
        
        subgraph "Student Metrics"
            Performance["get_student_performance(sessionid, userid)Returns correct, total, percentage,rank, avg_response_time"]
            AtRisk["get_at_risk_students(sessionid, threshold)Returns students with percentage or response_time > mean + 2*stddev"]
            TopPerf["get_top_performers(sessionid, limit)Returns top N students by percentage"]
            Missing["get_missing_participants(sessionid, courseid)Returns enrolled users with 0 responses"]
        end
        
        subgraph "Advanced Analytics"
            Badges["get_performance_badges(sessionid)Returns mostimproved, fastestresponder,mostconsistent"]
            Anomalies["get_anomalies(sessionid)Detects suspicious_speed (and perfect_fast (100% correct, Returns highest_performing andlowest_performing questions"]
            Timeline["get_engagement_timeline(sessionid)Returns 20 intervals with peaks/dips"]
            Distribution["get_participation_distribution(sessionid, courseid)Returns high/moderate/low/none counts"]
            ScoreDist["get_score_distribution(sessionid, buckets)Returns frequency by percentage range"]
        end
        
        subgraph "Cache Management"
            Invalidate["invalidate_cache(sessionid)Deletes ~15 cache keys"]
        end
    end
    
    CacheDef[response_stats cachemode: APPLICATIONttl: 2 secondsstaticacceleration: true]
    
    Constructor --> CacheDef
    GetCurrent --> CacheDef
    Summary --> CacheDef
    Performance --> CacheDef
    AtRisk --> CacheDef
    Timeline --> CacheDef
```

**Sources:** [classes/analytics_engine.php:32-1480]()

### Session Summary Metrics

The `get_session_summary()` method aggregates session-wide statistics ([analytics_engine.php:172-248]()):

**Computed Fields:**
- `total_participants`: COUNT(DISTINCT userid) from responses
- `avg_score`: Average of per-user (SUM(iscorrect) / COUNT(*)) percentages
- `completion_rate`: Percentage of users who answered all `numquestions`
- `avg_response_time`: Average of all `responsetime` values
- `total_responses`: Total response count
- `session_status`: Current session status (ready/active/completed)
- `current_question`: 0-indexed question number

**Cache Key:** `session_summary_{$sessionid}`

**Sources:** [classes/analytics_engine.php:172-248]()

### Question Breakdown

The `get_question_breakdown()` method returns an array of statistics for each question in the session ([analytics_engine.php:256-345]()):

**Per-Question Fields:**
- `question_id`: Question primary key
- `question_order`: Display order (1-indexed)
- `question_text`: Question text
- `correct_answer`: A/B/C/D
- `difficulty`: Predefined difficulty level
- `total_responses`: Response count
- `correct_responses`: Count of correct answers
- `success_rate`: Percentage correct
- `avg_response_time`: Average seconds to respond
- `min_response_time`: Fastest response
- `max_response_time`: Slowest response
- `answer_distribution`: Object with counts for {A, B, C, D}

**Cache Key:** `question_breakdown_{$sessionid}`

**Sources:** [classes/analytics_engine.php:256-345]()

### Student Performance Metrics

The `get_student_performance()` method supports both individual and bulk queries ([analytics_engine.php:354-476]()):

**Individual Student Mode** (when `$userid` is provided):
```php
$performance = $engine->get_student_performance($sessionid, $userid);
// Returns: {userid, correct, total, percentage, rank, avg_response_time}
```

**All Students Mode** (when `$userid` is null):
```php
$performances = $engine->get_student_performance($sessionid);
// Returns: Array of performance objects sorted by percentage DESC, avg_response_time ASC
// Each includes: {userid, firstname, lastname, fullname, correct, total, percentage, rank, avg_response_time}
```

**Rank Calculation:**
Rank is computed by counting how many students have a higher percentage:
```sql
SELECT COUNT(DISTINCT userid) + 1 as rank
FROM {classengage_responses}
WHERE sessionid = :sessionid
GROUP BY userid
HAVING (SUM(iscorrect) * 100.0 / COUNT(*)) > :percentage
```

**Cache Keys:** 
- Individual: `student_perf_{$sessionid}_{$userid}`
- All students: `all_students_perf_{$sessionid}`

**Sources:** [classes/analytics_engine.php:354-476]()

### At-Risk Student Detection

The `get_at_risk_students()` method identifies students needing intervention ([analytics_engine.php:531-612]()):

**Detection Criteria:**
1. **Low correctness**: Percentage  mean + 2*stddev

**Algorithm:**
```sql
-- First, calculate population statistics
SELECT AVG(avg_time) as mean, STDDEV(avg_time) as stddev
FROM (
    SELECT userid, AVG(responsetime) as avg_time
    FROM {classengage_responses}
    WHERE sessionid = :sessionid
    GROUP BY userid
) user_times

-- Then, find at-risk students
SELECT userid, ... AVG(responsetime) as avg_response_time
FROM {classengage_responses}
WHERE sessionid = :sessionid
GROUP BY userid
HAVING (SUM(iscorrect) * 100.0 / COUNT(*))  :timethreshold
ORDER BY percentage ASC, avg_response_time DESC
```

**Returned Fields:**
- `userid`, `firstname`, `lastname`, `fullname`
- `total_responses`, `correct_responses`, `percentage`, `avg_response_time`
- `reason`: Array with 'low_correctness' and/or 'slow_response'
- `isatrisk`: Always true

**Cache Key:** `at_risk_{$sessionid}_{$threshold}`

**Sources:** [classes/analytics_engine.php:531-612]()

### Performance Badges

The `get_performance_badges()` method awards special recognition ([analytics_engine.php:746-866]()):

**Badge Types:**

1. **Most Improved**: Largest percentage gain from previous session
   - Requires at least one completed previous session
   - Returns: `{userid, fullname, improvement, current_percentage, previous_percentage}`

2. **Fastest Responder**: Lowest average response time
   - Simple MIN(AVG(responsetime))
   - Returns: `{userid, fullname, avg_time}`

3. **Most Consistent**: Lowest standard deviation in response times
   - Requires at least 2 responses (HAVING COUNT(*) > 1)
   - Returns: `{userid, fullname, stddev}`

**Cache Key:** `performance_badges_{$sessionid}`

**Sources:** [classes/analytics_engine.php:746-866]()

### Anomaly Detection

The `get_anomalies()` method flags suspicious response patterns ([analytics_engine.php:874-957]()):

**Anomaly Types:**

| Type | Condition | Severity | Description |
|------|-----------|----------|-------------|
| `suspicious_speed` | AVG(responsetime)  1,           // 1-indexed interval number
    'timestamp' => 1234567890, // Unix timestamp of interval start
    'label' => '14:30',        // Formatted time string
    'count' => 15,             // Response count in this interval
    'is_peak' => false,        // True if this is a peak
    'is_dip' => false          // True if  75%: "Broad participation across class"
- Else if none > 0: "Quiet period identified. Consider a recap."
- Else: Empty string

**Cache Key:** `participation_distribution_{$sessionid}_{$courseid}`

**Sources:** [classes/analytics_engine.php:1163-1248]()

### Caching Strategy

All analytics methods follow a read-through cache pattern:

```mermaid
graph TD
    Start[Method called] --> CheckCache{Cache exists?}
    CheckCache -->|Yes| CacheHit{Cache hit?}
    CheckCache -->|No| DirectQuery[Query database]
    CacheHit -->|Yes| ReturnCached[Return cached data]
    CacheHit -->|No| Query[Query database]
    Query --> Store[Store in cacheTTL: 2s]
    Store --> Return[Return data]
    DirectQuery --> Return
```

**Cache Configuration** ([db/caches.php:28-36]()):
- **Mode:** `cache_store::MODE_APPLICATION`
- **TTL:** 2 seconds (matches typical AJAX polling interval)
- **Static Acceleration:** Enabled with size 10 (within-request caching)
- **Simple Keys:** True (string keys only)
- **Simple Data:** False (complex objects allowed)

**Invalidation:**

The `invalidate_cache()` method is called after each response submission ([analytics_engine.php:484-522]()). It deletes approximately 15 cache key patterns:

- `current_question_{$sessionid}`
- `session_summary_{$sessionid}`
- `question_breakdown_{$sessionid}`
- `all_students_perf_{$sessionid}`
- `engagement_timeline_{$sessionid}`
- `engagement_level_{$sessionid}`
- `activity_counts_{$sessionid}`
- `responsiveness_{$sessionid}`
- `comprehension_summary_{$sessionid}`
- `concept_difficulty_{$sessionid}`
- `response_trends_{$sessionid}`
- `recommendations_{$sessionid}`
- `participation_distribution_{$sessionid}_{$courseid}`

**Performance Impact:**
The 2-second TTL provides near-real-time updates while significantly reducing database load. During active sessions with 50 students polling every 2 seconds, caching reduces database queries from ~25 per second to ~0.5 per second.

**Sources:** [classes/analytics_engine.php:49-61](), [classes/analytics_engine.php:484-522](), [db/caches.php:28-36]()

---

## Data Transformation

The `chart_data_transformer` class converts analytics engine output into Chart.js-compatible format. All three methods are pass-through functions since `analytics_engine` already structures data correctly for JavaScript consumption.

### Transformation Methods

```mermaid
graph LR
    subgraph "Input from analytics_engine"
        Timeline["get_engagement_timeline()Returns array of intervals"]
        Difficulty["comprehension_analyzerget_concept_difficulty()Returns array of questions"]
        Distribution["get_participation_distribution()Returns object with counts"]
    end
    
    subgraph "chart_data_transformer"
        TransformTimeline["transform_timeline_data()Pass-through"]
        TransformDifficulty["transform_difficulty_data()Pass-through"]
        TransformDistribution["transform_distribution_data()Pass-through"]
        TransformAll["transform_all_chart_data()Aggregates all three"]
    end
    
    subgraph "Output to JavaScript"
        JSONTimeline["timeline: [{interval, label, count, is_peak, is_dip}]"]
        JSONDifficulty["difficulty: [{question_text, correctness_rate}]"]
        JSONDistribution["distribution: {high, moderate, low, none}"]
    end
    
    Timeline --> TransformTimeline --> JSONTimeline
    Difficulty --> TransformDifficulty --> JSONDifficulty
    Distribution --> TransformDistribution --> JSONDistribution
    
    TransformTimeline --> TransformAll
    TransformDifficulty --> TransformAll
    TransformDistribution --> TransformAll
```

**Sources:** [classes/chart_data_transformer.php:34-88]()

### Data Structures

**Timeline Data** ([chart_data_transformer.php:42-46]()):
```php
[
    ['interval' => 1, 'label' => '14:30', 'count' => 12, 'is_peak' => true, 'is_dip' => false],
    ['interval' => 2, 'label' => '14:31', 'count' => 8, 'is_peak' => false, 'is_dip' => false],
    ['interval' => 3, 'label' => '14:32', 'count' => 3, 'is_peak' => false, 'is_dip' => true]
]
```

**Difficulty Data** ([chart_data_transformer.php:54-58]()):
```php
[
    ['question_text' => 'What is 2+2?', 'correctness_rate' => 95.5],
    ['question_text' => 'Solve x^2 + 5x + 6 = 0', 'correctness_rate' => 45.2]
]
```

**Distribution Data** ([chart_data_transformer.php:66-70]()):
```php
{
    'high' => 15,      // 5+ responses
    'moderate' => 10,  // 2-4 responses
    'low' => 5,        // 1 response
    'none' => 3        // 0 responses
}
```

**Aggregated Output** ([chart_data_transformer.php:80-87]()):
```php
{
    'timeline' => [...],
    'difficulty' => [...],
    'distribution' => {...}
}
```

**Sources:** [classes/chart_data_transformer.php:34-88]()

---

## Client-Side Visualization

The `analytics_charts.js` AMD module initializes Chart.js visualizations using the transformed data. It handles three chart types with accessibility features.

### Chart Initialization Flow

```mermaid
sequenceDiagram
    participant Page as HTML Page
    participant Module as analytics_charts.js
    participant ChartJS as Chart.js Library
    participant Str as Moodle String API
    
    Page->>Page: Embed JSON in data attribute#analytics-chart-data
    Page->>Module: Load AMD module
    Module->>Module: init()
    Module->>Page: getElementById('analytics-chart-data')
    Page-->>Module: Return element
    Module->>Module: Parse JSON from data-chartdata
    Module->>Module: initEngagementTimeline(timeline)
    Module->>Str: get_strings(['engagementtimeline', 'timelinepeak', ...])
    Str-->>Module: Return translations
    Module->>ChartJS: new Chart(ctx, config)
    ChartJS-->>Module: Chart instance
    Module->>Module: Set aria-label with text alternative
    
    Module->>Module: initConceptDifficulty(difficulty)
    Module->>Str: get_strings(['conceptdifficulty'])
    Str-->>Module: Return translations
    Module->>ChartJS: new Chart(ctx, config)
    
    Module->>Module: initParticipationDistribution(distribution)
    Module->>Str: get_strings(['participationdistribution', ...])
    Str-->>Module: Return translations
    Module->>ChartJS: new Chart(ctx, config)
```

**Sources:** [amd/src/analytics_charts.js:168-211]()

### Timeline Chart Configuration

**Chart Type:** Line chart with area fill ([analytics_charts.js:219-337]())

**Visual Elements:**
- **Line color:** `#0f6cbf` (primary blue)
- **Background fill:** `rgba(15, 108, 191, 0.1)` (10% opacity blue)
- **Point radius:** 
  - Normal: 3px
  - Peak (green): 6px
  - Dip (orange): 6px
  - Hover: 8px
- **Line tension:** 0.3 (curved lines)

**Peaks and Dips:**
Points are colored based on flags from backend:
```javascript
if (interval.is_peak) {
    pointBackgroundColors.push(COLORS.TIMELINE_PEAK);    // '#28a745'
    pointRadius.push(CHART_CONFIG.POINT_RADIUS_HIGHLIGHT); // 6
} else if (interval.is_dip) {
    pointBackgroundColors.push(COLORS.TIMELINE_DIP);      // '#fd7e14'
    pointRadius.push(CHART_CONFIG.POINT_RADIUS_HIGHLIGHT); // 6
} else {
    pointBackgroundColors.push(COLORS.TIMELINE_LINE);     // '#0f6cbf'
    pointRadius.push(CHART_CONFIG.POINT_RADIUS_NORMAL);   // 3
}
```

**Tooltip Customization:**
Tooltips append peak/dip labels:
```javascript
label: function(context) {
    const interval = timelineData[context.dataIndex];
    let label = context.dataset.label + ': ' + context.parsed.y;
    if (interval.is_peak) {
        label += ' (Peak engagement)';
    } else if (interval.is_dip) {
        label += ' (Attention dip)';
    }
    return label;
}
```

**Accessibility:**
Canvas receives descriptive `aria-label`:
```javascript
canvasData.canvas.setAttribute('aria-label', 
    chartTitle + '. ' + generateTimelineTextAlternative(timelineData));
```

**Sources:** [amd/src/analytics_charts.js:219-337]()

### Difficulty Chart Configuration

**Chart Type:** Horizontal bar chart ([analytics_charts.js:345-441]())

**Color Coding by Correctness Rate:**
```javascript
function getDifficultyColor(correctnessRate) {
    if (correctnessRate >= 70) {
        return COLORS.DIFFICULTY_EASY;    // '#28a745' (green)
    } else if (correctnessRate >= 50) {
        return COLORS.DIFFICULTY_MODERATE; // '#ffc107' (yellow)
    }
    return COLORS.DIFFICULTY_HARD;        // '#dc3545' (red)
}
```

**Label Truncation:**
Question texts longer than 40 characters are truncated with ellipsis:
```javascript
const labels = difficultyData.map(function(concept) {
    const text = concept.question_text;
    return text.length > CHART_CONFIG.LABEL_MAX_LENGTH ?
        text.substring(0, CHART_CONFIG.LABEL_MAX_LENGTH) + '...' : text;
});
```

**Tooltip Enhancement:**
Tooltips display the full question text:
```javascript
tooltip: {
    callbacks: {
        title: function(context) {
            // Show full question text even if label is truncated
            return difficultyData[context[0].dataIndex].question_text;
        },
        label: function(context) {
            return 'Correctness: ' + context.parsed.x.toFixed(1) + '%';
        }
    }
}
```

**X-Axis Configuration:**
- Range: 0-100%
- Tick format: Append '%' symbol
- Title: "Correctness Rate (%)"

**Sources:** [amd/src/analytics_charts.js:345-441]()

### Distribution Chart Configuration

**Chart Type:** Doughnut chart ([analytics_charts.js:449-535]())

**Category Colors:**
```javascript
const backgroundColors = [
    COLORS.PARTICIPATION_HIGH,      // '#28a745' (green)
    COLORS.PARTICIPATION_MODERATE,  // '#17a2b8' (blue)
    COLORS.PARTICIPATION_LOW,       // '#ffc107' (yellow)
    COLORS.PARTICIPATION_NONE       // '#6c757d' (gray)
];
```

**Labels:**
Retrieved from language strings:
- `participationhigh`: "High (5+ responses)"
- `participationmoderate`: "Moderate (2-4)"
- `participationlow`: "Low (1)"
- `participationnone`: "None"

**Tooltip with Percentages:**
```javascript
tooltip: {
    callbacks: {
        label: function(context) {
            const count = context.parsed;
            const percentage = totalStudents > 0
                ? ((count / totalStudents) * 100).toFixed(1)
                : 0;
            return context.label + ': ' + count + ' (' + percentage + '%)';
        }
    }
}
```

**Legend:**
Positioned at bottom to maximize chart area.

**Sources:** [amd/src/analytics_charts.js:449-535]()

### Accessibility Features

All charts implement WCAG AA accessibility standards:

**Text Alternatives:**
Each canvas has a descriptive `aria-label` generated by helper functions ([analytics_charts.js:544-613]()):

```javascript
// Timeline example
"Timeline shows 20 intervals with 342 total responses, averaging 17.1 responses per interval. 
Peak engagement at 14:32, 14:45. Attention dips at 14:38, 15:02."

// Difficulty example
"Chart shows 12 concepts with average correctness of 68.3%. 
3 difficult, 5 moderate, 4 well-understood."

// Distribution example
"Distribution of 45 students: 18 high participation, 15 moderate, 8 low, 4 no participation."
```

**Color Contrast:**
All colors meet WCAG AA contrast requirements ([analytics_charts.js:50-68]()):
- Minimum contrast ratio: 4.5:1
- Colors tested against white backgrounds

**Keyboard Navigation:**
Chart.js provides built-in keyboard support:
- Arrow keys navigate data points
- Enter/Space trigger tooltips
- Tab focuses chart canvas

**Reduced Motion:**
Charts respect `prefers-reduced-motion` media query (handled by CSS, not JS).

**Sources:** [amd/src/analytics_charts.js:33-68](), [amd/src/analytics_charts.js:544-613]()

### Chart Lifecycle Management

**Singleton Storage:**
Chart instances are stored in a module-level object to prevent memory leaks:
```javascript
let chartInstances = {
    timeline: null,
    difficulty: null,
    distribution: null
};
```

**Destruction:**
Before creating a new chart, existing instances are destroyed:
```javascript
const destroyChartIfExists = function(chartKey) {
    if (chartInstances[chartKey]) {
        chartInstances[chartKey].destroy();
        chartInstances[chartKey] = null;
    }
};
```

**Cleanup API:**
The `destroyCharts()` public method destroys all chart instances, useful for page navigation or data refresh.

**Sources:** [amd/src/analytics_charts.js:71-108](), [amd/src/analytics_charts.js:619-626]()

---

## Styling System

The analytics dashboard uses a comprehensive CSS design system with custom properties defined in `styles.css`.

### CSS Custom Properties

**Color Palette** ([styles.css:14-40]()):
```css
.mod-classengage {
    /* Primary colors */
    --ce-primary: #4a90a4;
    --ce-primary-light: #e8f4f8;
    --ce-primary-dark: #3a7287;
    
    /* Status colors */
    --ce-success: #5cb85c;
    --ce-success-light: #edf7ed;
    --ce-danger: #d9534f;
    --ce-danger-light: #fbeaea;
    --ce-warning: #f0ad4e;
    --ce-warning-light: #fef6e8;
    --ce-info: #5bc0de;
    --ce-info-light: #e8f6fa;
    
    /* Neutral palette */
    --ce-gray-50: #fafbfc;
    --ce-gray-100: #f4f6f8;
    /* ... grays 200-900 */
}
```

**Spacing Scale** ([styles.css:42-47]()):
```css
--ce-space-xs: 0.5rem;   /* 8px */
--ce-space-sm: 0.75rem;  /* 12px */
--ce-space-md: 1.25rem;  /* 20px */
--ce-space-lg: 2rem;     /* 32px */
--ce-space-xl: 3rem;     /* 48px */
```

**Sources:** [styles.css:14-61]()

### Analytics Component Styles

**Tab Navigation** ([styles.css:341-383]()):
- Horizontal tabs with bottom border indicator
- Active tab has primary color border and light background
- Hover effect changes background to gray-50
- Focus outline at 2px for accessibility

**Analytics Cards** ([styles.css:388-415]()):
- White background with gray-200 border
- Subtle box shadow (shadow-sm)
- Hover elevates shadow to shadow-md
- Card header with bottom border separator

**Status Cards** ([styles.css:143-164]()):
- Large numeric value (2.25rem font size, 700 weight)
- Uppercase title with letter-spacing
- Color-coded values based on card border color

**Filter Toolbar** ([styles.css:675-735]()):
- Sticky positioning (top: 0, z-index: 100)
- White background with border and shadow
- Form inputs with focus states (primary color border + light shadow)

**Engagement Indicators** ([styles.css:451-490]()):
- Inline badge style with colored background and border
- Three levels: high (green), moderate (yellow), low (red)
- Font size 1.1rem, font weight 600

**Difficulty Badges** ([styles.css:495-517]()):
- Smaller inline badges (0.8rem font size)
- Three difficulties: easy (green), moderate (yellow), difficult (red)

**Recommendation Cards** ([styles.css:522-597]()):
- Left border (4px) color-coded by priority
- Light colored backgrounds matching border
- 6 priority levels with distinct colors
- Icon + text + priority badge layout

**Chart Containers** ([styles.css:657-670]()):
- Fixed height (350px) with responsive adjustment
- White background wrapper with border and shadow
- Padding for visual breathing room

**Sources:** [styles.css:341-735]()

### Responsive Breakpoints

**Large Screens (< 992px)** ([styles.css:1146-1154]()):
- Reduce status card value font size to 1.75rem
- Reduce metric value font size to 1.1rem

**Medium Screens (< 768px)** ([styles.css:1156-1208]()):
- Stack tabs vertically
- Change tab indicator from bottom to left border
- Reduce card padding
- Single column analytics grid
- Reduce chart height to 280px

**Small Screens (< 576px)** ([styles.css:1210-1234]()):
- Further reduce tab font size to 0.85rem
- Reduce chart height to 220px
- Smaller status card values (1.5rem)

**Sources:** [styles.css:1146-1234]()

### Accessibility Enhancements

**Screen Reader Only** ([styles.css:1030-1040]()):
- `.sr-only` class for visually hidden but screen reader accessible content
- Uses clip-path and absolute positioning technique

**Focus Styles** ([styles.css:1043-1050]()):
- 2px solid primary color outline
- 2px offset for visibility
- Applied to all interactive elements

**High Contrast Mode** ([styles.css:1053-1066]()):
```css
@media (prefers-contrast: high) {
    .mod-classengage .analytics-tab.active {
        border-bottom-width: 4px;  /* Thicker indicator */
    }
    .mod-classengage .recommendation-card {
        border-left-width: 5px;     /* More prominent */
    }
}
```

**Reduced Motion** ([styles.css:1069-1082]()):
```css
@media (prefers-reduced-motion: reduce) {
    .mod-classengage .card,
    .mod-classengage .analytics-tab,
    /* ... all animated elements ... */ {
        transition: none;
    }
    .mod-classengage .live-indicator {
        animation: none;
    }
}
```

**Sources:** [styles.css:1030-1082]()

### RTL Language Support

Full support for right-to-left languages with mirrored layouts ([styles.css:1088-1140]()):

```css
[dir="rtl"] .mod-classengage .sort-indicator {
    right: auto;
    left: var(--ce-space-sm);  /* Flip positioning */
}

[dir="rtl"] .mod-classengage .card.border-primary {
    border-left-width: 1px;
    border-right-width: 3px;   /* Flip accent border */
}
```

**Sources:** [styles.css:1088-1140]()

### Print Styles

Optimized for printing reports ([styles.css:1240-1263]()):
- Hide tab navigation (show all content)
- Remove shadows for print clarity
- Use `page-break-inside: avoid` on cards and charts
- Hide interactive buttons

**Sources:** [styles.css:1240-1263]()