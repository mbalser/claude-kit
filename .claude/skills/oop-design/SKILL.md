---
name: oop-design
description: Use when designing or reviewing classes in object-oriented languages (Python, Java, C#, Kotlin, TypeScript class-based, Ruby, etc.). Class-level rules — composition over inheritance, one class one responsibility, CQRS at method level, dispatch dicts over if/elif chains, structural typing for external services. Universal block-level rules live in `code-quality`.
when_to_use: When designing or reviewing classes in object-oriented languages — class structure, method decomposition, dependency injection.
user-invocable: false
---

# OOP Design

These rules apply to class-based object-oriented languages — Python, Java, C#, Kotlin, TypeScript-class, Ruby, etc. The rules are language-agnostic; concrete syntax examples per language live in the language skill (e.g. `python` for Python forms).

For language-neutral block-level rules (DRY, ≤30-line units, max nesting 2), see `code-quality`.

## Composition over inheritance

Prefer injecting collaborators over subclassing. Where the language supports structural typing, use it instead of abstract base classes; otherwise use the language's smallest-surface interface mechanism (interface, trait, etc.).

## External services behind an interface

Every connection to an external service (databases, embedding models, LLM providers, message queues, file stores) must be accessed through the language's interface mechanism (Protocol, interface, trait, etc.), never directly. Concrete implementations are injected via constructor parameters. This allows swapping the backing service (e.g. SQLite → PostgreSQL, hash encoder → sentence-transformer) without modifying consumers.

## Compose by passing dependencies as constructor arguments

Build behavior by injecting collaborators, not by extending classes. The constructor names everything the class depends on; tests can supply fakes.

## One class, one responsibility

A class must have exactly one reason to change. If a class accumulates methods from multiple orthogonal concerns, extract each concern into its own collaborator class. The litmus test: *can you describe the class's purpose in a single sentence without "and"?*

## Every method must belong to the class's core topic

If a method serves a different domain than the class's declared responsibility, it is a foreign concern and must be extracted. A class that "also manages" something is a class with two jobs.

## Shared data ≠ shared class

Two method groups that access the same data structure but never call each other belong in separate classes that receive the data structure as a constructor dependency. Co-location by data is not cohesion.

## Prefer many small classes over few large ones

A 100-line class with 5 focused methods is easier to extend, test, and replace than a 400-line class with 20 methods. New behavior should be addable by creating a new collaborator, not by appending methods to an existing class.

## Read-only property boilerplate is a smell

If a class has more than 3–4 read-only properties just to expose internal state to other classes, the classes are too tightly coupled. Consider whether the consumer should receive the data directly instead.

## CQRS at the method level

Separate methods that read state from methods that write state; a method must do one or the other, never both:

- **Query** — reads and returns data, has no observable side effects, never mutates stored state.
- **Command** — mutates stored state, returns nothing.

The accepted exceptions are:

1. Factory/builder methods that construct and return a new object without touching existing stored state.
2. Orchestration methods invoked once per loop iteration or scheduler tick (sometimes called *tick-level*), whose return value is a summary of the work performed for the single caller that follows — splitting would force lock-step command+query pairs with no practical benefit. Such methods must be tagged at the top of their documentation comment with the literal text `Command + summary.` — in Python that's the first docstring line; in Java/C# the first JavaDoc/XML-doc line; in Kotlin/TypeScript/Ruby the first line of the leading comment block — so the exception is visible at every call site.

For concrete Python examples, see the `python` skill's "OOP idioms" section.

## Avoid large if/elif chains — use a dispatch table

Replace long `if/elif` chains keyed on a value with a table mapping keys to handler callables. Adding a case becomes adding a row, not editing a chain. Always handle the unknown-key case explicitly (raise or return a default); do not let a missing key crash silently or with an unhelpful built-in error.

For concrete Python examples, see the `python` skill's "OOP idioms" section.
