from rest_framework.permissions import BasePermission


# ============================================================
# Permissões base (por papel)
# ============================================================

class IsAdmin(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'ADMIN'


class IsDirector(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'DIRECTOR'


class IsTeacher(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'TEACHER'


class IsSupport(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role == 'SUPPORT'


# ============================================================
# Permissões compostas
# ============================================================

class IsAdminOrDirector(BasePermission):
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('ADMIN', 'DIRECTOR')


class IsAdminOrSelf(BasePermission):
    def has_object_permission(self, request, view, obj):
        return (
            request.user.role == 'ADMIN'
            or obj == request.user
        )


# ============================================================
# Permissões de gestão de usuários (SRS seção 4)
# ============================================================

class CanManageUsers(BasePermission):
    """
    View-level para listagem e criação de usuários.
    Apenas ADMIN e DIRECTOR.

    Ref: SRS seção 4 — TEACHER e SUPPORT não gerenciam usuários.
    """
    def has_permission(self, request, view):
        return request.user.is_authenticated and request.user.role in ('ADMIN', 'DIRECTOR')


class CanCreateUserWithRole(BasePermission):
    """
    View-level para POST de criação de usuário.
    - ADMIN: pode criar qualquer papel.
    - DIRECTOR: só pode criar TEACHER/SUPPORT.
    - Outros: bloqueados por CanManageUsers antes de chegar aqui.

    Ref: SRS seção 4 — CRUD de ADMIN/DIRECTOR é exclusivo de ADMIN.
    """
    PROTECTED_ROLES = ('ADMIN', 'DIRECTOR')

    def has_permission(self, request, view):
        if not request.user.is_authenticated:
            return False

        if request.method != 'POST':
            return True

        if request.user.role == 'ADMIN':
            return True

        target_role = request.data.get('role')
        return target_role not in self.PROTECTED_ROLES


class CanEditUser(BasePermission):
    """
    Object-level para GET/PUT/PATCH de usuário específico.
    - ADMIN: qualquer usuário.
    - DIRECTOR: TEACHER/SUPPORT.
    - Qualquer autenticado: a si mesmo (self-edit / self-view).

    Ref: SRS seção 4 — CRUD de ADMIN/DIRECTOR é exclusivo de ADMIN;
    usuários comuns podem editar o próprio perfil.
    """
    PROTECTED_ROLES = ('ADMIN', 'DIRECTOR')

    def has_object_permission(self, request, view, obj):
        if obj == request.user:
            return True
        if request.user.role == 'ADMIN':
            return True
        if request.user.role == 'DIRECTOR':
            return obj.role not in self.PROTECTED_ROLES
        return False


class CanDeactivateUser(BasePermission):
    """
    Object-level para DELETE (desativação lógica).
    - Ninguém desativa a si mesmo (evita lock-out acidental).
    - ADMIN: qualquer outro usuário.
    - DIRECTOR: TEACHER/SUPPORT.
    - TEACHER e SUPPORT: não desativam ninguém.

    Ref: SRS seção 4.
    """
    PROTECTED_ROLES = ('ADMIN', 'DIRECTOR')

    def has_object_permission(self, request, view, obj):
        if obj == request.user:
            return False
        if request.user.role == 'ADMIN':
            return True
        if request.user.role == 'DIRECTOR':
            return obj.role not in self.PROTECTED_ROLES
        return False
