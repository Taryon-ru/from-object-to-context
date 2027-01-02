# From Object to Context

## Abstract

Most access models start by asking what a user is permitted to do. But in real systems, this is not enough.

Access does not depend solely on the user and their role. It depends on the object, the relationships between objects and subjects, the scope of those relationships, the state of the object, publication, delegation, and other facts relevant to a specific action.

Therefore, access ceases to be a property of the user or a property of the object. It becomes the result of a relationship between them. This book examines the path from the object to the access context.

First, the object is considered as the subject matter of an action. Then, relationships and facts relevant to security are identified around it. The context is formed from these. Rules are applied to this context and produce an effective permission. After that, the permission must not only be computed, but also applied to physical data. This creates the complete chain:

```text
Объект
→ Отношения
→ Контекст
→ Правила
→ Эффективное разрешение
→ Авторизация
→ Доступ к данным
```


Special attention is paid to derivative security models, projections, consistency, recovery, and the boundary between authorization and the physical enforcement of constraints on data.

At the same time, the book does not propose a single technological implementation method. The same model can be implemented in an application, a separate authorization service, a database, or a combination of these.

The main idea of the book is simple:

> **Access cannot be built correctly without understanding the relationships that exist around the object.**

Therefore, security architecture does not start with a permission table. It starts with an understanding of the object itself and the context in which an action is performed upon it.
