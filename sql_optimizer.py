#!/usr/bin/env python3
import sys
import re
from dataclasses import dataclass, field
from typing import List, Optional, Set, Tuple, Dict
from enum import Enum

class NodeType(Enum):
    # query tree operations
    RELATION = "RELATION"
    SELECTION = "SELECTION"
    PROJECTION = "PROJECTION"
    JOIN = "JOIN"
    CARTESIAN = "CARTESIAN"
    GROUP_BY = "GROUP_BY"
    HAVING = "HAVING"
    ORDER_BY = "ORDER_BY"

class JoinType(Enum):
    # different joins
    INNER = "INNER JOIN"
    LEFT_OUTER = "LEFT OUTER JOIN"
    RIGHT_OUTER = "RIGHT OUTER JOIN"
    FULL_OUTER = "FULL OUTER JOIN"
    CROSS = "CROSS JOIN"

@dataclass
class QueryNode:
    # nodes of query tree
    node_type: NodeType
    children: List['QueryNode'] = field(default_factory=list)
    
    # different attributes for different node types
    attributes: List[str] = field(default_factory=list)  # projections
    predicate: str = ""  # selections/joins
    relation_name: str = ""  # base relations
    alias: str = ""  # table alias
    join_type: Optional[JoinType] = None  # joins
    group_by_attrs: List[str] = field(default_factory=list)  # GROUP BY
    order_by_attrs: List[str] = field(default_factory=list)  # ORDER BY

class SQLParser:
    # SQL tokenizer/pasrser
    
    def __init__(self):
        self.query = ""
        self.tokens = []
        
    def parse(self, sql_query: str) -> Dict:
        # parse SQL query and return a dictionary with all query components
        self.query = self.clean_query(sql_query)
        
        result = {
            'select': self.extract_select(),
            'from': self.extract_from(),
            'where': self.extract_where(),
            'group_by': self.extract_group_by(),
            'having': self.extract_having(),
            'order_by': self.extract_order_by()
        }
        
        return result
    
    def clean_query(self, query: str) -> str:
        # remove extra whitespace, newlines and trailing semicolon
        query = ' '.join(query.split())
        query = query.rstrip(';')
        return query
    
    def extract_select(self) -> List[str]:
        # extract the SELECT clause attributes
        pattern = r'SELECT\s+(.*?)\s+FROM'
        match = re.search(pattern, self.query, re.IGNORECASE)
        if match:
            select_clause = match.group(1)
            attributes = self.split_by_comma(select_clause)
            return [attr.strip() for attr in attributes]
        return []
    
    def extract_from(self) -> List[Dict]:
        # extract FROM clause: tables, aliases, and joins.
        # find FROM clause
        pattern = r'FROM\s+(.*?)(?:\s+WHERE|\s+GROUP\s+BY|\s+HAVING|\s+ORDER\s+BY|$)'
        match = re.search(pattern, self.query, re.IGNORECASE)
        if not match:
            return []
        
        from_clause = match.group(1).strip()
        
        # parse joins
        tables = []
        
        # check for JOIN
        if re.search(r'\bJOIN\b', from_clause, re.IGNORECASE):
            tables = self.parse_explicit_joins(from_clause)
        else:
            # comma-separated tables (cross join)
            tables = self.parse_comma_separated_tables(from_clause)
        
        return tables
    
    def parse_explicit_joins(self, from_clause: str) -> List[Dict]:
        # parse JOIN syntax
        tables = []
        
        # split by JOIN while preserving keywords
        parts = re.split(r'\b((?:INNER\s+)?(?:LEFT\s+OUTER\s+|RIGHT\s+OUTER\s+|FULL\s+OUTER\s+)?JOIN)\b', from_clause, flags=re.IGNORECASE)
        
        # first table (before JOIN)
        first_table = parts[0].strip()
        tables.append(self.parse_table_with_alias(first_table))
        
        # process JOIN pairs
        i = 1
        while i < len(parts):
            if i + 1 < len(parts):
                join_type = parts[i].strip().upper()
                join_clause = parts[i + 1].strip()
                
                # extract table and ON condition
                on_match = re.search(r'(.*?)\s+ON\s+(.*)', join_clause, re.IGNORECASE)
                if on_match:
                    table_part = on_match.group(1).strip()
                    on_condition = on_match.group(2).strip()
                    
                    table_info = self.parse_table_with_alias(table_part)
                    table_info['join_type'] = self.normalize_join_type(join_type)
                    table_info['join_condition'] = on_condition
                    tables.append(table_info)
            i += 2
        
        return tables
    
    def parse_comma_separated_tables(self, from_clause: str) -> List[Dict]:
        # parse comma-separated tables (cross join)
        tables = []
        parts = from_clause.split(',')
        
        for part in parts:
            table_info = self.parse_table_with_alias(part.strip())
            tables.append(table_info)
        
        return tables
    
    def parse_table_with_alias(self, table_str: str) -> Dict:
        # parse a table name with alias (optional)
        parts = table_str.split()
        table_info = {
            'table': parts[0],
            'alias': parts[1] if len(parts) > 1 else parts[0],
            'join_type': None,
            'join_condition': None
        }
        return table_info
    
    def normalize_join_type(self, join_str: str) -> JoinType:
        # convert join string to JoinType enum
        join_str = join_str.upper().strip()
        if 'LEFT' in join_str:
            return JoinType.LEFT_OUTER
        elif 'RIGHT' in join_str:
            return JoinType.RIGHT_OUTER
        elif 'FULL' in join_str:
            return JoinType.FULL_OUTER
        else:
            return JoinType.INNER
    
    def extract_where(self) -> str:
        pattern = r'WHERE\s+(.*?)(?:\s+GROUP\s+BY|\s+HAVING|\s+ORDER\s+BY|$)'
        match = re.search(pattern, self.query, re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    def extract_group_by(self) -> List[str]:
        pattern = r'GROUP\s+BY\s+(.*?)(?:\s+HAVING|\s+ORDER\s+BY|$)'
        match = re.search(pattern, self.query, re.IGNORECASE)
        if match:
            group_clause = match.group(1)
            return [attr.strip() for attr in group_clause.split(',')]
        return []
    
    def extract_having(self) -> str:
        pattern = r'HAVING\s+(.*?)(?:\s+ORDER\s+BY|$)'
        match = re.search(pattern, self.query, re.IGNORECASE)
        return match.group(1).strip() if match else ""
    
    def extract_order_by(self) -> List[str]:
        pattern = r'ORDER\s+BY\s+(.*?)$'
        match = re.search(pattern, self.query, re.IGNORECASE)
        if match:
            order_clause = match.group(1)
            return [attr.strip() for attr in order_clause.split(',')]
        return []
    
    def split_by_comma(self, text: str) -> List[str]:
        # split by comma, keep parentheses for functions
        parts = []
        current = ""
        paren_depth = 0
        
        for char in text:
            if char == '(':
                paren_depth += 1
                current += char
            elif char == ')':
                paren_depth -= 1
                current += char
            elif char == ',' and paren_depth == 0:
                parts.append(current)
                current = ""
            else:
                current += char
        
        if current:
            parts.append(current)
        
        return parts

class QueryTreeBuilder:
    # builds canonical query tree from parsed SQL.
    
    def build_canonical_tree(self, parsed_query: Dict) -> QueryNode:
        """
        build the canonical query tree with this structure (top to bottom):
        1. ORDER BY (if present)
        2. Projection (π)
        3. HAVING (if present)
        4. GROUP BY (if present)
        5. Selection (σ) - WHERE clause
        6. Join/Cartesian Product
        7. Base Relations
        """
        # start at the bottom
        relation_nodes = []
        for table in parsed_query['from']:
            rel_node = QueryNode(
                node_type=NodeType.RELATION,
                relation_name=table['table'],
                alias=table['alias']
            )
            relation_nodes.append((rel_node, table))
        
        # build join/cartesian product tree
        if len(relation_nodes) == 1:
            current_node = relation_nodes[0][0]
        else:
            current_node = self.build_join_tree(relation_nodes)
        
        # add WHERE clause
        if parsed_query['where']:
            select_node = QueryNode(
                node_type=NodeType.SELECTION,
                predicate=parsed_query['where'],
                children=[current_node]
            )
            current_node = select_node
        
        # add GROUP BY
        if parsed_query['group_by']:
            group_node = QueryNode(
                node_type=NodeType.GROUP_BY,
                group_by_attrs=parsed_query['group_by'],
                children=[current_node]
            )
            current_node = group_node
        
        # add HAVING
        if parsed_query['having']:
            having_node = QueryNode(
                node_type=NodeType.HAVING,
                predicate=parsed_query['having'],
                children=[current_node]
            )
            current_node = having_node
        
        # add projection (SELECT)
        project_node = QueryNode(
            node_type=NodeType.PROJECTION,
            attributes=parsed_query['select'],
            children=[current_node]
        )
        current_node = project_node
        
        # add ORDER BY
        if parsed_query['order_by']:
            order_node = QueryNode(
                node_type=NodeType.ORDER_BY,
                order_by_attrs=parsed_query['order_by'],
                children=[current_node]
            )
            current_node = order_node
        
        return current_node
    
    def build_join_tree(self, relation_nodes: List[Tuple[QueryNode, Dict]]) -> QueryNode:
        # build join/cartesian product tree, joins with ON conditions are handled separately.
        
        # start with first table
        current_node = relation_nodes[0][0]
        
        # add remaining tables
        for i in range(1, len(relation_nodes)):
            rel_node, table_info = relation_nodes[i]
            
            if table_info['join_type']:
                # explicit join with condition
                join_node = QueryNode(
                    node_type=NodeType.JOIN,
                    join_type=table_info['join_type'],
                    predicate=table_info['join_condition'],
                    children=[current_node, rel_node]
                )
                current_node = join_node
            else:
                # implicit cross join (cartesian product)
                cross_node = QueryNode(
                    node_type=NodeType.CARTESIAN,
                    children=[current_node, rel_node]
                )
                current_node = cross_node
        
        return current_node

class QueryOptimizer:
    # applies step-by-step heuristic optimization rules

    def optimize(self, canonical_tree: QueryNode) -> QueryNode:
        # apply all optimization rules and return the optimized tree, showing the tree after each major transformation step
        self.optimization_steps = []
        tree = canonical_tree
        
        print("QUERY OPTIMIZATION PROCESS")
        
        # Rule 1 & 2: Break up conjunctive selections and push them down
        print("-" * 100)
        print("RULE #1 & #2: Break Up Selections and Push Down")
        print("-" * 100)
        
        tree = self.apply_rule_1_and_2(tree)
        self.record_step("After Rule #1 & #2", tree, "Selections split and pushed down to appropriate relations")
        
        # Rule 3: Reorder selections by selectivity
        print("-" * 100)
        print("RULE #3: Apply Most Selective Conditions First")
        print("-" * 100)
        
        tree = self.apply_rule_3(tree)
        self.record_step("After Rule #3", tree, "Selections reordered by estimated selectivity")
        
        # Rule 4: Replace Cartesian Product + Selection with Join
        print("-" * 100)
        print("RULE #4: Convert Cartesian Products to Joins")
        print("-" * 100)
        
        tree = self.apply_rule_4(tree)
        self.record_step("After Rule #4", tree, "Cartesian products converted to join operations")
        
        # Rule 5: Push projections down
        print("-" * 100)
        print("RULE #5: Push Projections Down")
        print("-" * 100)
        
        tree = self.apply_rule_5(tree)
        self.record_step("After Rule #5", tree, "Projections added to minimize data carried through pipeline")
        
        print("=" * 100)
        print("OPTIMIZATION COMPLETE")
        print("=" * 100)
        
        return tree
    
    def record_step(self, step_name: str, tree: QueryNode, description: str):
        # record an optimization step with its tree state
        self.optimization_steps.append({
            'name': step_name,
            'tree': tree,
            'description': description
        })
        
        # visualize the tree
        visualizer = TreeVisualizer()
        tree_str = visualizer.visualize(tree)
            
        # indent tree for clarity
        for line in tree_str.split('\n'):
            print(f"  {line}")
            
        print(f"\n{step_name}: {description}")
    
    def apply_rule_1_and_2(self, tree: QueryNode) -> QueryNode:
        # Rule 1 & 2: Break up conjunctive selections and push them down
        tree = self.break_up_selections(tree)
        tree = self.push_selections_down(tree)
        
        return tree
    
    def break_up_selections(self, node: QueryNode) -> QueryNode:
        # break up AND conditions
        if node.node_type == NodeType.SELECTION:
            # splitter (around parentheses)
            predicates = self.split_and_conditions(node.predicate)
            
            if len(predicates) > 1:
                # create chain of selection nodes
                current = node.children[0] if node.children else None
                for pred in reversed(predicates):
                    new_select = QueryNode(
                        node_type=NodeType.SELECTION,
                        predicate=pred.strip(),
                        children=[current] if current else []
                    )
                    current = new_select
                return current
        
        # recursively process children
        if node.children:
            node.children = [self.break_up_selections(child) for child in node.children]
        
        return node
    
    def split_and_conditions(self, predicate: str) -> List[str]:
        # split predicate by AND, around parentheses and OR
        # no OR 
        if ' OR ' not in predicate.upper():
            # Split by AND
            parts = re.split(r'\s+AND\s+', predicate, flags=re.IGNORECASE)
            return [p.strip() for p in parts]
        else:
            # has OR, no splitting
            return [predicate]
    
    def push_selections_down(self, node: QueryNode) -> QueryNode:
        # push selection nodes down as far as possible in the tree.
        # collect any chain of consecutive selections
        selections = []
        current = node
        while current and current.node_type == NodeType.SELECTION:
            selections.append((current.predicate, current))
            current = current.children[0] if current.children else None
        
        if not selections:
            # no selections to push, just recurse on children
            if node.children:
                node.children = [self.push_selections_down(child) for child in node.children]
            return node
        
        # selections to push, current points to the below all selections
        if not current:
            return node
        
        # if the node is cartesian product or join, distribute selections
        if current.node_type in [NodeType.CARTESIAN, NodeType.JOIN]:
            return self.distribute_selections(selections, current)
        
        # if not, rebuild the selection chain and recurse
        for pred, sel_node in reversed(selections):
            new_sel = QueryNode(
                node_type=NodeType.SELECTION,
                predicate=pred,
                children=[current]
            )
            current = new_sel
        
        # recurse on the bottom node
        if current.children:
            current.children = [self.push_selections_down(child) for child in current.children]
        
        return current
    
    def distribute_selections(self, selections: List[Tuple[str, QueryNode]], target_node: QueryNode) -> QueryNode:
        # distribute selections around a cartesian product or join.
        if len(target_node.children) < 2:
            # rebuild selection chain if no distributing
            current = target_node
            for pred, _ in reversed(selections):
                current = QueryNode(NodeType.SELECTION, predicate=pred, children=[current])
            return current
        
        left_child = target_node.children[0]
        right_child = target_node.children[1]
        
        left_tables = self.get_relation_aliases(left_child)
        right_tables = self.get_relation_aliases(right_child)
        
        # categorize selections
        left_selections = []
        right_selections = []
        join_selections = []
        
        for pred, _ in selections:
            pred_tables = self.extract_table_prefixes_from_predicate(pred)
            
            if not pred_tables:
                # no table references, keep above
                join_selections.append(pred)
            elif pred_tables.issubset(left_tables):
                left_selections.append(pred)
            elif pred_tables.issubset(right_tables):
                right_selections.append(pred)
            else:
                # references both sides, join condition
                join_selections.append(pred)
        
        # build left subtree with its selections
        left_result = left_child
        for pred in reversed(left_selections):
            left_result = QueryNode(NodeType.SELECTION, predicate=pred, children=[left_result])
        target_node.children[0] = self.push_selections_down(left_result)
        
        # build right subtree with its selections
        right_result = right_child
        for pred in reversed(right_selections):
            right_result = QueryNode(NodeType.SELECTION, predicate=pred, children=[right_result])
        target_node.children[1] = self.push_selections_down(right_result)
        
        # recurse on the target node itself (ested structures)
        target_node = self.push_selections_down(target_node)
        
        # rebuild join conditions above target
        result = target_node
        for pred in reversed(join_selections):
            result = QueryNode(NodeType.SELECTION, predicate=pred, children=[result])
        
        return result
    
    def extract_table_prefixes_from_predicate(self, predicate: str) -> Set[str]:
        # extract table aliases from a predicate
        pattern = r'([A-Za-z_][A-Za-z0-9_]*)\.'
        matches = re.findall(pattern, predicate)
        return set(matches)
    
    def get_relation_aliases(self, node: QueryNode) -> Set[str]:
        # get all relation aliases available from this node and its children
        aliases = set()
        
        if node.node_type == NodeType.RELATION:
            aliases.add(node.alias)
        else:
            # recursively collect from children
            for child in node.children:
                aliases.update(self.get_relation_aliases(child))
        
        return aliases
    
    def extract_attributes_from_predicate(self, predicate: str) -> Set[str]:
        # match patterns like "E.Essn", "P.Pname"
        pattern = r'([A-Za-z_][A-Za-z0-9_]*\.[A-Za-z_][A-Za-z0-9_]*)'
        matches = re.findall(pattern, predicate)
        return set(matches)
    
    def apply_rule_3(self, tree: QueryNode) -> QueryNode:
        # Rule 3: Reorder selections so most restrictive come first
        tree = self.reorder_selections(tree)
        
        return tree
    
    def reorder_selections(self, node: QueryNode) -> QueryNode:
        # reorder cascaded selections by estimated selectivity
        # collect all consecutive selection nodes
        selections = []
        current = node
        
        while current and current.node_type == NodeType.SELECTION:
            selections.append(current)
            current = current.children[0] if current.children else None
        
        if len(selections) <= 1:
            # nothing to reorder, recurse on children
            if node.children:
                node.children = [self.reorder_selections(child) for child in node.children]
            return node
        
        # sort by selectivity (most selective first)
        selections.sort(key=lambda n: self.estimate_selectivity(n.predicate))
        
        # rebuild the chain
        for i in range(len(selections) - 1):
            selections[i].children = [selections[i + 1]]
        
        # connect last selection to original child
        selections[-1].children = [current] if current else []
        
        # recurse on the child
        if current:
            selections[-1].children[0] = self.reorder_selections(current)
        
        return selections[0]
    
    def estimate_selectivity(self, predicate: str) -> float:
        # estimate selectivity of a predicate
        """
        Rules of thumb:
        - equality on key/unique attribute: ~0.0 (very selective)
        - equality on regular attribute: ~0.1
        - range predicate: ~0.3
        - everything else: ~0.5
        """
        predicate_lower = predicate.lower()
        
        # check for equality on unique/key attribute
        if '=' in predicate and ('name' in predicate_lower or 'id' in predicate_lower):
            return 0.01
        
        # equality predicate
        if '=' in predicate and 'or' not in predicate_lower:
            return 0.1
        
        # range predicate
        if any(op in predicate for op in ['>', '<', '>=', '<=']):
            return 0.3
        
        # OR predicate
        if 'or' in predicate_lower:
            return 0.6
        
        return 0.5
    
    def apply_rule_4(self, tree: QueryNode) -> QueryNode:
        # Rule 4: Replace Cartesian Product + Selection with Join
        tree = self.convert_cartesian_to_join_recursive(tree)
        
        return tree
    
    def convert_cartesian_to_join_recursive(self, node: QueryNode) -> QueryNode:
        # recursively find and convert patterns where a selection above a cartesian product can be converted to a join
        # check if node is a selection above a cartesian product first
        if node.node_type == NodeType.SELECTION and node.children:
            child = node.children[0]
            
            # check if this is a selection above a cartesian product
            if child.node_type == NodeType.CARTESIAN:
                # check if this selection is a join condition
                pred_tables = self.extract_table_prefixes_from_predicate(node.predicate)
                
                left_tables = self.get_relation_aliases(child.children[0]) if len(child.children) > 0 else set()
                right_tables = self.get_relation_aliases(child.children[1]) if len(child.children) > 1 else set()
                
                # if predicate references both sides, convert to join
                left_refs = pred_tables.intersection(left_tables)
                right_refs = pred_tables.intersection(right_tables)
                
                if left_refs and right_refs:
                    # join condition: convert X + σ to ⋈
                    join_node = QueryNode(
                        node_type=NodeType.JOIN,
                        join_type=JoinType.INNER,
                        predicate=node.predicate,
                        children=child.children
                    )
                    # recurse on the join node's children
                    join_node.children = [self.convert_cartesian_to_join_recursive(c) for c in join_node.children]
                    return join_node
        
        # recursively process children if no conversion happened
        if node.children:
            node.children = [self.convert_cartesian_to_join_recursive(child) for child in node.children]
        
        return node
    
    def apply_rule_5(self, tree: QueryNode) -> QueryNode:
        # Rule 5: Push projections down
        tree = self.push_projections_down(tree)
        
        return tree
    
    def push_projections_down(self, node: QueryNode, required_attrs: Optional[Set[str]] = None) -> QueryNode:
        # push projections down, keeping track of required attributes.
        if node.node_type == NodeType.PROJECTION:
            # top-level projection
            required_attrs = set(node.attributes)
            
            # trace down to collect all required attributes
            required_attrs = self.collect_all_required_attrs(node, required_attrs)
            
            # process children with required attributes
            if node.children:
                node.children[0] = self.insert_projections(node.children[0], required_attrs)
            
            return node
        
        # for other nodes, process children
        if node.children:
            for i, child in enumerate(node.children):
                node.children[i] = self.push_projections_down(child, required_attrs)
        
        return node
    
    def collect_all_required_attrs(self, node: QueryNode, required_attrs: Set[str]) -> Set[str]:
        # collect all required attributes including those from GROUP BY, HAVING, and aggregations.
        if not node.children:
            return required_attrs
        
        child = node.children[0] if node.children else None
        if not child:
            return required_attrs
        
        # check for HAVING and extract attributes from predicate
        if child.node_type == NodeType.HAVING:
            having_attrs = self.extract_attributes_from_predicate(child.predicate)
            required_attrs = required_attrs.union(having_attrs)
            child = child.children[0] if child.children else None
        
        # check for GROUP BY and add grouping attributes
        if child and child.node_type == NodeType.GROUP_BY:
            # Add GROUP BY attributes
            if child.group_by_attrs:
                required_attrs = required_attrs.union(set(child.group_by_attrs))
            child = child.children[0] if child.children else None
        
        # extract attributes from aggregation functions in the projection
        for attr in list(required_attrs):
            agg_attrs = self.extract_attrs_from_aggregation(attr)
            required_attrs = required_attrs.union(agg_attrs)
        
        # continue recursively
        if child:
            return self.collect_all_required_attrs(child, required_attrs)
        
        return required_attrs
    
    def extract_attrs_from_aggregation(self, attr: str) -> Set[str]:
        # extract the actual attribute from aggregation functions.
        # pattern for aggregation functions
        agg_pattern = r'(COUNT|SUM|AVG|MIN|MAX|STDDEV|VARIANCE)\s*\(\s*([^)]+)\s*\)'
        
        attrs = set()
        matches = re.findall(agg_pattern, attr, re.IGNORECASE)
        
        for match in matches:
            agg_attr = match[1].strip()
            # skip COUNT(*) or similar
            if agg_attr != '*' and '(' not in agg_attr:
                attrs.add(agg_attr)
        
        return attrs
    
    def insert_projections(self, node: QueryNode, required_attrs: Set[str]) -> QueryNode:
        # for joins, we can project on each side
        if node.node_type in [NodeType.JOIN, NodeType.CARTESIAN]:
            # Determine which attributes are needed from each child
            if len(node.children) >= 2:
                left_child = node.children[0]
                right_child = node.children[1]
                
                # extract attributes from join condition
                join_attrs = self.extract_attributes_from_predicate(node.predicate) if node.predicate else set()
                
                # add join attributes to required
                required_attrs = required_attrs.union(join_attrs)
                
                # determine left and right required attributes
                left_attrs = self.filter_attrs_by_relation(required_attrs, left_child)
                right_attrs = self.filter_attrs_by_relation(required_attrs, right_child)
                
                # insert projections if beneficial
                if left_attrs and len(left_attrs) < len(required_attrs):
                    proj_node = QueryNode(
                        node_type=NodeType.PROJECTION,
                        attributes=list(left_attrs),
                        children=[left_child]
                    )
                    node.children[0] = proj_node
                
                if right_attrs and len(right_attrs) < len(required_attrs):
                    proj_node = QueryNode(
                        node_type=NodeType.PROJECTION,
                        attributes=list(right_attrs),
                        children=[right_child]
                    )
                    node.children[1] = proj_node
        
        # recurse on children
        if node.children:
            for i, child in enumerate(node.children):
                node.children[i] = self.insert_projections(child, required_attrs)
        
        return node
    
    def filter_attrs_by_relation(self, attrs: Set[str], node: QueryNode) -> Set[str]:
        # filter attributes that belong to a specific relation
        if node.node_type == NodeType.RELATION:
            alias = node.alias
            return {attr for attr in attrs if attr.startswith(alias + '.')}
        
        # for other nodes, collect from children
        result = set()
        for child in node.children:
            result.update(self.filter_attrs_by_relation(attrs, child))
        return result


class TreeVisualizer:
    def visualize(self, tree: QueryNode) -> str:
        # create a visualization of the tree, using proper relational algebra notation with centered layout.
        # build the tree structure with positions
        tree_data = self.measure_tree(tree)
        
        # render it
        lines = []
        self.render_tree(tree, tree_data, lines, 0, tree_data['width'] // 2)
        
        # convert all lines to strings
        result = []
        for line in lines:
            if isinstance(line, list):
                result.append(''.join(line))
            else:
                result.append(line if line else '')
        
        return '\n'.join(result)
    
    def measure_tree(self, node: QueryNode) -> dict:
        # measure the tree to determine layout
        if not node.children:
            # Leaf node
            text = self.get_node_text(node)
            return {'width': len(text) + 4, 'height': 3, 'text': text, 'children': []}
        
        # measure children
        children_data = [self.measure_tree(child) for child in node.children]
        
        # calculate this node's dimensions
        text = self.get_node_text(node)
        text_width = len(text)
        
        # total width is sum of children widths plus spacing
        children_width = sum(c['width'] for c in children_data)
        spacing = 4 * (len(children_data) - 1) if len(children_data) > 1 else 0
        total_width = max(text_width + 4, children_width + spacing)
        
        return {
            'width': total_width,
            'height': 4 + max(c['height'] for c in children_data),
            'text': text,
            'children': children_data
        }
    
    def render_tree(self, node: QueryNode, tree_data: dict, lines: list, row: int, center_col: int):
        # for selection and projection nodes, put symbol and predicate on separate lines
        if node.node_type in [NodeType.SELECTION, NodeType.PROJECTION]:
            symbol = "σ" if node.node_type == NodeType.SELECTION else "π"
            self.place_text(lines, row, center_col, symbol)
            
            # predicate/attributes on next line
            detail = node.predicate if node.node_type == NodeType.SELECTION else ', '.join(node.attributes)
            detail_width = len(detail)
            detail_start = center_col - detail_width // 2
            self.place_text(lines, row + 1, detail_start, detail)
            row_offset = 2
        else:
            # for other nodes, just text
            text = tree_data['text']
            text_width = len(text)
            start_col = center_col - text_width // 2
            self.place_text(lines, row, start_col, text)
            row_offset = 1
        
        if not node.children:
            return
        
        # vertical line down
        self.place_text(lines, row + row_offset, center_col, "|")
        
        # calculate children positions
        children_data = tree_data['children']
        if len(children_data) == 1:
            # single child, directly below
            self.render_tree(node.children[0], children_data[0], lines, row + row_offset + 1, center_col)
        else:
            # multiple children, spread horizontally
            total_children_width = sum(c['width'] for c in children_data)
            spacing = 8  # Increased spacing for readability
            total_width = total_children_width + spacing * (len(children_data) - 1)
            
            # starting position for leftmost child
            left_start = center_col - total_width // 2
            
            # calculate child centers
            child_centers = []
            current_col = left_start
            for child_data in children_data:
                child_center = current_col + child_data['width'] // 2
                child_centers.append(child_center)
                current_col += child_data['width'] + spacing
            
            # draw connection using simple characters
            if len(children_data) == 2:
                left_center = child_centers[0]
                right_center = child_centers[1]
                
                # simple X connection
                gap = right_center - left_center
                mid_row = row + row_offset + 1
                
                # single slashes
                self.place_text(lines, mid_row, left_center + gap // 4, "/")
                self.place_text(lines, mid_row, center_col, "X")
                self.place_text(lines, mid_row, right_center - gap // 4, "\\")
                
                # render children
                self.render_tree(node.children[0], children_data[0], lines, row + row_offset + 2, left_center)
                self.render_tree(node.children[1], children_data[1], lines, row + row_offset + 2, right_center)
            else:
                # multiple children, horizontal line with drops
                leftmost = child_centers[0]
                rightmost = child_centers[-1]
                
                # horizontal connector
                for col in range(leftmost, rightmost + 1):
                    self.place_text(lines, row + row_offset + 1, col, "─")
                
                # verticals down
                for center in child_centers:
                    self.place_text(lines, row + row_offset + 2, center, "|")
                
                # render children
                for i, (child, child_data) in enumerate(zip(node.children, children_data)):
                    self.render_tree(child, child_data, lines, row + row_offset + 3, child_centers[i])
    
    def get_node_text(self, node: QueryNode) -> str:
        # get text representation
        if node.node_type == NodeType.PROJECTION:
            attrs = ', '.join(node.attributes)
            return f"π{attrs}"
        
        elif node.node_type == NodeType.SELECTION:
            return f"σ{node.predicate}"
        
        elif node.node_type == NodeType.JOIN:
            if node.predicate:
                return f"⋈{node.predicate}"
            return "⋈"
        
        elif node.node_type == NodeType.CARTESIAN:
            return "×"
        
        elif node.node_type == NodeType.RELATION:
            return node.relation_name.upper()
        
        elif node.node_type == NodeType.GROUP_BY:
            attrs = ', '.join(node.group_by_attrs)
            return f"GROUP BY {attrs}"
        
        elif node.node_type == NodeType.HAVING:
            return f"HAVING {node.predicate}"
        
        elif node.node_type == NodeType.ORDER_BY:
            attrs = ', '.join(node.order_by_attrs)
            return f"ORDER BY {attrs}"
        
        return node.node_type.value
    
    def place_text(self, lines: list, row: int, col: int, text: str):
        # ensure row exists
        while len(lines) <= row:
            lines.append([])
        
        # ensure the line is a list
        if not isinstance(lines[row], list):
            lines[row] = list(lines[row]) if lines[row] else []
        
        # ensure line is long enough
        while len(lines[row]) <= col + len(text):
            lines[row].append(' ')
        
        # place text
        for i, char in enumerate(text):
            if col + i < len(lines[row]):
                lines[row][col + i] = char
            else:
                lines[row].append(char)

class SQLGenerator:
    # converts optimized query tree back into SQL.
    
    def generate(self, tree: QueryNode) -> str:
        # generate SQL from a query tree
        select_clause = ""
        from_clause = ""
        where_clause = ""
        group_by_clause = ""
        having_clause = ""
        order_by_clause = ""
        
        # process the tree
        current = tree
        
        # ORDER BY
        if current.node_type == NodeType.ORDER_BY:
            order_by_clause = "ORDER BY " + ", ".join(current.order_by_attrs)
            current = current.children[0] if current.children else None
        
        # PROJECTION (SELECT)
        if current and current.node_type == NodeType.PROJECTION:
            select_clause = "SELECT " + ", ".join(current.attributes)
            current = current.children[0] if current.children else None
        
        # HAVING
        if current and current.node_type == NodeType.HAVING:
            having_clause = "HAVING " + current.predicate
            current = current.children[0] if current.children else None
        
        # GROUP BY
        if current and current.node_type == NodeType.GROUP_BY:
            group_by_clause = "GROUP BY " + ", ".join(current.group_by_attrs)
            current = current.children[0] if current.children else None
        
        # process rest (WHERE, FROM)
        if current:
            from_where = self.generate_from_where(current)
            from_clause = from_where['from']
            where_clause = from_where['where']
        
        # assemble the query
        query_parts = [select_clause, from_clause]
        if where_clause:
            query_parts.append(where_clause)
        if group_by_clause:
            query_parts.append(group_by_clause)
        if having_clause:
            query_parts.append(having_clause)
        if order_by_clause:
            query_parts.append(order_by_clause)
        
        return '\n'.join(query_parts) + ';'
    
    def generate_from_where(self, node: QueryNode) -> Dict[str, str]:
        # generate FROM and WHERE clauses from the lower part of the tree
        # skip over any top-level selections to find the FROM structure
        selections_above = []
        current = node
        
        while current and current.node_type == NodeType.SELECTION:
            selections_above.append(current.predicate)
            current = current.children[0] if current.children else None
        
        # collect all selection predicates within the tree
        all_selections = selections_above + self.collect_non_join_selections(current)
        
        # generate FROM clause
        from_clause = self.generate_from(current)
        
        # generate WHERE clause from collected selections
        where_clause = ""
        if all_selections:
            where_clause = "WHERE " + " AND ".join(all_selections)
        
        return {'from': from_clause, 'where': where_clause}
    
    def collect_non_join_selections(self, node: QueryNode) -> List[str]:
        selections = []
        
        if node.node_type == NodeType.SELECTION:
            # check if this selection's child is a JOIN
            child = node.children[0] if node.children else None
            if not child or child.node_type != NodeType.JOIN:
                # Not a join condition, collect it
                selections.append(node.predicate)
            # recurse on child
            if child:
                selections.extend(self.collect_non_join_selections(child))
        
        elif node.node_type in [NodeType.JOIN, NodeType.CARTESIAN]:
            # recurse on children of joins/cartesian products
            for child in node.children:
                selections.extend(self.collect_non_join_selections(child))
        
        elif node.node_type == NodeType.PROJECTION:
            # skip projections, recurse on child
            if node.children:
                selections.extend(self.collect_non_join_selections(node.children[0]))
        
        elif node.children:
            # for other nodes, recurse on children
            for child in node.children:
                selections.extend(self.collect_non_join_selections(child))
        
        return selections
    
    def generate_from(self, node: QueryNode) -> str:
        # generate FROM clause from join/relation nodes
        if not node:
            return "FROM"
        
        if node.node_type == NodeType.RELATION:
            if node.alias != node.relation_name:
                return f"FROM {node.relation_name} {node.alias}"
            return f"FROM {node.relation_name}"
        
        elif node.node_type == NodeType.JOIN:
            left_from = self.generate_from_subtree(node.children[0])
            right_from = self.generate_from_subtree(node.children[1])
            join_type = node.join_type.value if node.join_type else "INNER JOIN"
            return f"FROM {left_from} {join_type} {right_from} ON {node.predicate}"
        
        elif node.node_type == NodeType.CARTESIAN:
            parts = []
            for child in node.children:
                parts.append(self.generate_from_subtree(child))
            return "FROM " + ", ".join(parts)
        
        elif node.node_type == NodeType.SELECTION:
            # skip over selections to get to relations/joins
            return self.generate_from(node.children[0] if node.children else None)
        
        elif node.node_type == NodeType.PROJECTION:
            # skip over projections to get to relations/joins
            return self.generate_from(node.children[0] if node.children else None)
        
        return "FROM"
    
    def generate_from_subtree(self, node: QueryNode) -> str:
        # generate FROM clause part for a subtree without FROM keyword
        if node.node_type == NodeType.RELATION:
            if node.alias != node.relation_name:
                return f"{node.relation_name} {node.alias}"
            return node.relation_name
        
        elif node.node_type == NodeType.JOIN:
            left_part = self.generate_from_subtree(node.children[0])
            right_part = self.generate_from_subtree(node.children[1])
            join_type = node.join_type.value if node.join_type else "INNER JOIN"
            return f"({left_part} {join_type} {right_part} ON {node.predicate})"
        
        elif node.node_type == NodeType.CARTESIAN:
            parts = []
            for child in node.children:
                part = self.generate_from_subtree(child)
                parts.append(part)
            return ", ".join(parts)
        
        elif node.node_type == NodeType.SELECTION:
            # skip over selections
            return self.generate_from_subtree(node.children[0] if node.children else None)
        
        elif node.node_type == NodeType.PROJECTION:
            # skip over projections
            return self.generate_from_subtree(node.children[0] if node.children else None)
        
        # for any other node type, traverse children
        if node.children:
            return self.generate_from_subtree(node.children[0])
        
        return ""

def main():
    if len(sys.argv) < 2:
        print("Usage: python optimizer.py <query_file.sql>")
        sys.exit(1)
    
    filename = sys.argv[1]
    with open(filename, 'r') as f:
        query = f.read()
    
    print("Input SQL Query:")
    print(query)
    print("-" * 100)
    
    # parse the query
    parser = SQLParser()
    parsed_query = parser.parse(query)
    
    # build canonical tree
    builder = QueryTreeBuilder()
    canonical_tree = builder.build_canonical_tree(parsed_query)
    
    visualizer = TreeVisualizer()
    print("Canonical Query Tree:")
    print(visualizer.visualize(canonical_tree))
    print("-" * 100)
    
    # optimize
    optimizer = QueryOptimizer()
    optimized_tree = optimizer.optimize(canonical_tree)
    
    print("Optimized Query Tree:")
    print(visualizer.visualize(optimized_tree))
    print("-" * 100)
    
    # generate optimized SQL
    generator = SQLGenerator()
    optimized_sql = generator.generate(optimized_tree)
    
    print("Optimized SQL Query:")
    print(optimized_sql)
    print("-" * 100)

if __name__ == "__main__":
    main()