import { useState } from 'react';
import {
  Badge,
  Button,
  Card,
  CardBody,
  CardDescription,
  CardFooter,
  CardHeader,
  CardTitle,
  EmptyState,
  Input,
  Modal,
  Select,
  Skeleton,
  SkeletonCard,
  SkeletonText,
  TD,
  TH,
  TBody,
  THead,
  TR,
  Table,
  TablePagination,
  TableSkeleton,
} from '../../components/ui';
import { useToast } from '../../components/ui/Toast/ToastContext';

export default function DesignSystem() {
  const toast = useToast();
  const [modalOpen, setModalOpen] = useState(false);
  const [page, setPage] = useState(1);

  return (
    <div className="mx-auto flex max-w-5xl flex-col gap-10 px-6 py-10">
      <div>
        <h1 className="text-3xl font-extrabold text-text">Design System</h1>
        <p className="text-sm text-text-secondary">
          Vitrine dos componentes base. Rota disponível apenas em desenvolvimento.
        </p>
      </div>

      {/* Buttons */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Button</h2>
        <div className="flex flex-wrap gap-3">
          <Button>Primary</Button>
          <Button variant="secondary">Secondary</Button>
          <Button variant="ghost">Ghost</Button>
          <Button variant="danger">Danger</Button>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Button size="sm">Small</Button>
          <Button size="md">Medium</Button>
          <Button size="lg">Large</Button>
        </div>
        <div className="flex flex-wrap items-center gap-3">
          <Button loading>Salvando...</Button>
          <Button disabled>Desabilitado</Button>
          <Button fullWidth>Full width</Button>
        </div>
      </section>

      {/* Inputs */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Input</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Input label="Nome" placeholder="João Silva" />
          <Input
            label="E-mail"
            type="email"
            placeholder="joao@exemplo.com"
            helperText="Usaremos apenas para contato."
          />
          <Input
            label="Senha"
            type="password"
            placeholder="••••••••"
            error="Senha deve ter no mínimo 8 caracteres."
          />
          <Input label="Buscar" placeholder="Pesquisar..." />
        </div>
      </section>

      {/* Select */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Select</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <Select
            label="Turno"
            placeholder="Selecione um turno"
            options={[
              { value: 'MORNING', label: 'Manhã' },
              { value: 'AFTERNOON', label: 'Tarde' },
              { value: 'EVENING', label: 'Noite' },
              { value: 'INTEGRAL', label: 'Integral' },
            ]}
          />
          <Select
            label="Status"
            error="Status é obrigatório."
            options={[{ value: 'OPERATIONAL', label: 'Operacional' }]}
          />
        </div>
      </section>

      {/* Badge */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Badge</h2>
        <div className="flex flex-wrap items-center gap-2">
          <Badge>Default</Badge>
          <Badge variant="primary">Primary</Badge>
          <Badge variant="success">Success</Badge>
          <Badge variant="warning">Warning</Badge>
          <Badge variant="danger">Danger</Badge>
          <Badge variant="info">Info</Badge>
        </div>
      </section>

      {/* Card */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Card</h2>
        <Card>
          <CardHeader>
            <div>
              <CardTitle>Quadra Poliesportiva</CardTitle>
              <CardDescription>Ginásio coberto • 4 vagas/hora</CardDescription>
            </div>
            <Badge variant="success">Operacional</Badge>
          </CardHeader>
          <CardBody>
            <p className="text-sm text-text-secondary">
              Conteúdo do card. Pode conter texto, tabelas, formulários, etc.
            </p>
          </CardBody>
          <CardFooter>
            <Button variant="ghost">Cancelar</Button>
            <Button>Salvar</Button>
          </CardFooter>
        </Card>
      </section>

      {/* Skeleton */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Skeleton</h2>
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
          <div className="rounded-2xl border border-slate-200 bg-surface p-6">
            <Skeleton className="mb-3 h-5 w-1/3" />
            <SkeletonText lines={3} />
          </div>
          <SkeletonCard />
        </div>
      </section>

      {/* EmptyState */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">EmptyState</h2>
        <Card>
          <EmptyState
            title="Nenhuma reserva encontrada"
            description="Quando houver reservas no período selecionado, elas aparecerão aqui."
            action={<Button>Criar reserva</Button>}
          />
        </Card>
      </section>

      {/* Modal */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Modal</h2>
        <Button onClick={() => setModalOpen(true)}>Abrir modal</Button>
        <Modal
          open={modalOpen}
          onClose={() => setModalOpen(false)}
          title="Confirmar ação"
          description="Tem certeza que deseja cancelar esta reserva?"
          footer={
            <>
              <Button variant="ghost" onClick={() => setModalOpen(false)}>
                Cancelar
              </Button>
              <Button
                variant="danger"
                onClick={() => {
                  setModalOpen(false);
                  toast.success('Reserva cancelada.');
                }}
              >
                Confirmar
              </Button>
            </>
          }
        >
          <p className="text-sm text-text-secondary">
            Esta ação é terminal e não pode ser desfeita.
          </p>
        </Modal>
      </section>

      {/* Toast */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Toast</h2>
        <div className="flex flex-wrap gap-3">
          <Button onClick={() => toast.success('Reserva criada.', 'Quadra 2 • 14:00–15:30')}>
            Success
          </Button>
          <Button onClick={() => toast.error('Erro ao salvar.', 'Tente novamente.')}>
            Error
          </Button>
          <Button onClick={() => toast.info('Novo aviso disponível.')}>Info</Button>
          <Button onClick={() => toast.warning('Quadra em manutenção.')}>
            Warning
          </Button>
        </div>
      </section>

      {/* Table */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">Table + Pagination</h2>
        <Table>
          <THead>
            <TR>
              <TH>Nome</TH>
              <TH>Tipo</TH>
              <TH>Status</TH>
              <TH>Ações</TH>
            </TR>
          </THead>
          <TBody>
            <TR>
              <TD>Quadra 1</TD>
              <TD>Poliesportiva</TD>
              <TD>
                <Badge variant="success">Operacional</Badge>
              </TD>
              <TD>
                <Button size="sm" variant="ghost">
                  Ver
                </Button>
              </TD>
            </TR>
            <TR>
              <TD>Quadra 2</TD>
              <TD>Poliesportiva</TD>
              <TD>
                <Badge variant="warning">Manutenção</Badge>
              </TD>
              <TD>
                <Button size="sm" variant="ghost">
                  Ver
                </Button>
              </TD>
            </TR>
          </TBody>
        </Table>
        <TablePagination
          page={page}
          pageSize={20}
          total={42}
          onPageChange={setPage}
        />
      </section>

      {/* Table skeleton */}
      <section className="flex flex-col gap-4">
        <h2 className="text-xl font-bold text-text">TableSkeleton</h2>
        <TableSkeleton rows={3} columns={4} />
      </section>
    </div>
  );
}