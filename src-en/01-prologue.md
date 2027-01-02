<div style="font-size: 24px; font-weight: bold; font-style: italic; text-align: right;">
Understanding is meant for those<br>
who are capable of seeing what connects the separate.
</div>

When a person looks at a cup of tea and sees in it the cooling Sun, or in the hum of a laptop fan—an echo of the impending heat death of the Universe, they overcome chaos.

They unite the "separate."

The cup ceases to be merely a cup. The hum—merely a hum. Behind the separate phenomena a connection is revealed, and behind the connection—a whole.

Here is where understanding begins: not in the ability to see more objects, but in the ability to see what connects them.

---



# Prologue

Usually, a conversation about access starts with the user.

There is a user.  
They have a role.  
The role has permissions.

A simple chain emerges:

```text
User → Role → Permission
```

For a simple system, this may be sufficient. But then the first object appears whose access cannot be described by a role alone. One document is available to one department, but not another. One project is available to several groups. One user is a project participant, but not the owner of a specific document. One object is published in one area, but remains hidden in another.

A user may have the right to read an object, but not to modify it. Another user may have the right to modify, but only while the object is in a certain state. And sometimes access arises not from a single relationship, but from several.

For example:

```text
User
  ↓ member of
Group
  ↓ has role in
Project
  ↓ contains
Object
```

None of these connections on its own is a permission. But together they can become the basis for one. Here the familiar model begins to break down.

The problem is not that the system lacks enough roles. The problem is that a role describes only one part of the relationships existing around an object.

---

## From User to Object

To understand access, one must ask a different question:

> What exactly is the user trying to do?

Now three elements appear:

```text
Subject → Action → Object
```

A subject performs an action on an object. But even this is not enough. One must know why the subject is related to the object.

Are they the owner?
A project participant?
A group member?
Granted delegation?
Do they have a role in a specific scope?
Is the object published where that role applies?

A single answer may not be enough. Therefore, yet another level arises between the object and the decision.

**Context.**

---

## What Context Means

The word "context" is easily turned into yet another technical term.

Company.

Project.

Group.

Tenant.

Scope.

All of these may turn out to be part of a specific context. Yet none of them is context in its own right.

Context is the set of facts and relationships that matter for a specific decision.

Therefore, the same object can have different access contexts for different subjects. And even for the same subject, the context may differ depending on the action.

For example:

```text
User A → READ → Object X
```

and:

```text
User A → UPDATE → Object X
```

may use different rules. 

Context is not another permission. It is the foundation from which a permission can be computed.

---

## Relationships Matter More Than a Permission List

If one looks only at the final right, it is easy to lose the reason for its origin.

One can see:

```text
User A → READ → Object X
```

and not know why this permission exists. Yet in a real system, the reason may be more important than the result itself. The user gained access because:

```text
User A
   ↓
member of Group G
   ↓
Group G
   ↓
has role in Project P
   ↓
Project P
   ↓
contains Object X
```

If one removes any of these relationships, access may disappear. Consequently, changing a relationship simultaneously changes the security model. This is one of the central ideas of the book.

---

## Relationships Are Not Permissions

It is easy to make another mistake here. If a group is associated with a project, it does not yet mean that every member of the group can perform any action on every object of the project. A relationship states:

> Who is connected to whom.

A rule determines:

> What this connection means for a specific action.

Therefore, yet another level appears between the relationship and the decision:

```text
Relationship
    ↓
Context
    ↓
Rule
    ↓
Effective permission
    ↓
Decision
```

This is precisely where the core work of the access model takes place.

---

## From Logical Model to Data

Even after obtaining `ALLOW`, the task is not finished. A permission pertains to a logical object. But data resides physically. A single object may correspond to multiple rows. Multiple objects may reside in a single table. A single query may read data for many objects at once. Therefore, a second question arises:

> How not merely to make a decision, but to physically prevent forbidden data from being accessed?

Here Row-Level Security (RLS), query filtration, views, and other mechanisms come into play. But this is a different level of responsibility.

Authorization determines the admissibility of an action. The enforcement mechanism restricts the physical data.

---

## Why All This Complexity Is Needed

A fair question can be asked:

> Wouldn't it be simpler to just use roles?

Sometimes—yes. If the system is simple, a simple model is better than a complex one. But complexity cannot be eliminated if it already exists in the domain. If a system has:

```text
много субъектов
+
много объектов
+
отношения между ними
+
иерархии
+
области действия
+
публикации
+
делегирование
+
массовый доступ к данным
```

then these relationships exist regardless. They can either be expressed explicitly in the model or hidden within a set of special exceptions, conditions, and filters. The second option does not make the system simpler. It only makes the model less visible.

---

## What This Book Is About

This book does not start with a specific technology. It begins with the question:

> **What must the system know in order to make the correct access decision?**

The answer unfolds gradually. One must know the object. Then the relationships around it. Then isolate among them those that matter for a specific action.

From these facts, a context is formed. Rules are applied to the context. An effective permission is produced.

After that, the decision must be applied to the data. Thus a sequence emerges:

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

This sequence will be the subject of the book. Not as a specific product. Not as a specific framework. And not as the only possible implementation.

Instead, as a way of looking at a system where access is determined not by a single property of the user, but by the relationships between objects, subjects, and the context of their interaction.

---
