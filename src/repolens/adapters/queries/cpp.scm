; Tree-sitter queries for C++ (Tier 1)

(preproc_include) @include.stmt

(namespace_definition) @namespace.def
(class_specifier body: (field_declaration_list)) @class.def
(struct_specifier body: (field_declaration_list)) @struct.def
(enum_specifier body: (enumerator_list)) @enum.def

(function_definition) @func.def
(declaration declarator: (function_declarator)) @func.decl
(field_declaration declarator: (function_declarator)) @func.decl

(call_expression) @call.expr
