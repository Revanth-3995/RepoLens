; Tree-sitter queries for JavaScript / JSX (Tier 1)

(class_declaration) @class.def
(function_declaration) @func.def
(generator_function_declaration) @func.def
(method_definition) @method.def

(variable_declarator
  name: (identifier) @var_fn.name
  value: [(arrow_function) (function_expression)] @var_fn.val) @var_fn.def

(field_definition
  property: (property_identifier) @field_fn.name
  value: [(arrow_function) (function_expression)] @field_fn.val) @field_fn.def

(import_statement) @import.stmt
(export_statement source: (string)) @export_from.stmt

(call_expression) @call.expr
(new_expression) @new.expr
