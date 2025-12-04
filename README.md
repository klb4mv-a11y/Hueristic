# Heuristic Query Optimization

## Requirements

### Dependencies
- Python 3.7+

The program uses only built-in Python libraries:
- `re` - Regular expressions for parsing
- `dataclasses` - Data structure definitions
- `typing` - Type hints
- `enum` - Enumeration types
- `sys` / `argparse` - Command-line argument handling

### Installation and Setup
1. Extract the ZIP file
```bash
   unzip sql_query_optimizer.zip
```
   
2. Navigate to the project directory
```bash
   cd sql_query_optimizer
```

3. Verify file structure
```bash
   ls
```

   You should see:
```bash
   sql_optimizer.py          # main program
   README.md             # this file
   SQLExample1.sql       # Sample queries
   SQLExample2.sql       #       ''
   SQLExample3.sql       #       ''
```

## Execution Instructions

### Basic Usage
python3 optimizer.py <query_file.sql>

## Input Requirements

### File Format
- File Type: Plain text file (`.sql` or `.txt`)
- Content: A single-block SQL query

### Input Assumptions
The primary input for the program will be a single-block SQL query composed of standard SQL syntax and constructs such as:
    SELECT (with attribute lists, and aggregation functions such as `SUM`, `COUNT`, `AVG`, `MIN`, `MAX`)
    FROM (one or more relations, with or without joins) - Your program must support:
        Simple table aliases (e.g., FROM Employee E) for readability and mapping. 
        The use of comma-separated joins (e.g., FROM A, B...), i.e., Catesian Products. 
        INNER JOIN … ON …, LEFT OUTER JOIN … ON …, RIGHT OUTER JOIN … ON …, and FULL OUTER JOIN … ON … syntax for joining multiple relations.
    WHERE (with conjunctive/disjunctive predicates) 
    GROUP BY (for grouped aggregation) 
    HAVING (for post-group filtering) 
    ORDER BY (for sorting) 

## Output Description

### Console Output
The program generates a detailed console output showing the optimization process:

#### 1. Input SQL Query
Displays the original query as read from the file.

#### 2. Canonical Query Tree
The initial query tree in canonical form (before optimization).

**Notation:**
- `π` - Projection (SELECT)
- `σ` - Selection (WHERE conditions)
- `⋈` - Join
- `×` - Cartesian Product

#### 3. Optimization Steps
For each optimization rule applied, you'll see:
- Rule description
- Tree transformation
- Explanation of what changed

#### 4. Optimized Query Tree
The final optimized tree structure.

#### 5. Optimized SQL Query
The reconstructed SQL query after optimizations.

### Interpreting the Output

**What to Look For:**

1. Selection Push-Down: Check if WHERE conditions moved closer to base relations
   - More efficient: Filters data early
   - Look for `σ` nodes directly above `RELATION` nodes

2. Cartesian Product Elimination: Ensure `×` nodes are converted to `⋈` where possible
   - Cartesian products are expensive
   - Joins with conditions are more efficient

3. Projection Insertion: New `π` nodes may appear in the tree
   - Reduces data carried through the query pipeline

4. Selection Ordering: More selective conditions should appear first