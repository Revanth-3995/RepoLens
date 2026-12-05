; Tree-sitter queries for Java (Tier 1)

(package_declaration) @package.decl
(import_declaration) @import.decl

(class_declaration) @class.def
(interface_declaration) @interface.def
(enum_declaration) @enum.def
(record_declaration) @record.def

(method_declaration) @method.def
(constructor_declaration) @ctor.def

(method_invocation) @call.expr
(object_creation_expression) @new.expr
