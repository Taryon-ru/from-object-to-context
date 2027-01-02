# Epilogue

At the beginning of the book, access could be represented as a simple chain:

```text
User → Role → Permission
```

By the end, this chain has not disappeared anywhere.

It has simply turned out to be part of a larger model.

```text
Object
   ↓
Relationships
   ↓
Relevant facts
   ↓
Context
   ↓
Rules
   ↓
Effective permission
   ↓
Authorization
   ↓
Data enforcement
```

This does not mean the simple model was wrong.

It was incomplete.

For a simple system, this distinction may be sufficient.

For a complex system, one must see what lies between the user and the permission.

---

## First, there is the object

Any model does not start with a permission.

First, there is something upon which an action can be performed at all.

A document.

A project.

An order.

An item.

A record.

A file.

A piece of knowledge.

A service resource.

The object has an identity and meaning in the domain.

And only after this does the question arise:

> Who can do what with it?

---

## Around the object exist relationships

An object never exists in isolation.

It may belong to a subject.

Reside in a project.

Be part of a group.

Be published in a scope.

Have a state.

Be connected to other objects.

These relationships exist regardless of whether the system is checking them right now.

Some of them matter for security.

Some do not.

Therefore, the next step is not to take all the facts of the system.

One must identify the relevant ones.

---

## From relationships arises context

Context is not another entity that must necessarily be stored in a table.

It is a way to look at the relevant facts from the perspective of a specific decision.

For one request, the project matters.

For another, the owner.

For a third, the state of the object.

For a fourth, delegation.

Context depends on:

```text
Subject
Action
Object
```

Therefore, the same object does not have a single access context.

Context is generated anew for a specific question.

---

## Context becomes input for rules

Rules define the meaning of relationships.

The same connection can yield different results for different actions.

A project participant may read a document, but not close it.

An owner may modify an object, but lack the right to change its state.

A user may have a role, but only within a certain scope.

Therefore, rules cannot be replaced by the mere fact of a relationship's existence.

The relationship says that a connection exists.

The rule says what this connection means.

---

## Permission becomes a derived fact

Once the rules are applied, an effective permission appears.

It is no longer an initial fact.

It is the result of a computation:

```text
Context
   ↓
Rules
   ↓
Effective permission
```

This distinction is important not only theoretically.

Derived state can be materialized.

It can be indexed.

It can be replicated.

It can be rebuilt.

However, the source of truth remains the initial facts and rules.

---

## Access becomes part of the data architecture

At this point, the familiar separation ends:

```text
Data model
```

on the one hand, and:

```text
Security
```

on the other.

If security depends on relationships between objects, these relationships are already part of the data architecture.

If changing a relationship changes access, changing the relationship simultaneously becomes a change to the security model.

If permission is materialized in a projection, this projection becomes part of the data infrastructure.

If physical rows must be secured, the data boundary becomes part of the security model.

Therefore, security cannot be fully bolted on after the data model has already been built.

---

## But boundaries still exist

This does not mean the entire system must turn into one big security model.

Authentication remains a separate concern.

Business invariants remain a separate concern.

Encryption, auditing, backups, and operational trust have their own levels of responsibility.

Even the context is not a snapshot of the entire system.

A good model does not strive to describe everything.

It describes precisely those relationships and facts that are necessary to solve a specific class of problems.

---

## From object to context

Ultimately, the journey of this book can be reduced to four sentences.

> **The object defines possible relationships.**
> 
> **Relationships form the context.**
> 
> **Context determines access.**
> 
> **Access becomes part of the data architecture.**

This is not an algorithm for a specific system.

It is a way of looking at architecture.

When a new object appears, one must ask not only where it will be stored.

One must ask:

> What relationships can exist around it?

When a new relationship appears, one must ask:

> Does it change the access context?

When a new rule appears, one must ask:

> How does it alter the effective permission?

When a new table appears, one must ask:

> How is the logical object connected to the physical data?

And when a relationship changes, one must remember:

> It is possible that not only the domain state has changed. The security model itself has changed.

---

The first book was about the ability to see a vision and build a system from it.

This book begins with a different skill.

Seeing what connects the created objects.

Because a system does not begin where data appears.

It begins where relationships appear between them.

And it is precisely within these relationships that the true context of what is happening is often found.

---
