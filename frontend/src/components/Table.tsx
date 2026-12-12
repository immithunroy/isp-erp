import { type ButtonHTMLAttributes, type HTMLAttributes, type TdHTMLAttributes, type ThHTMLAttributes } from "react";
import { cn } from "../lib/utils";

export function Table({ className, ...props }: HTMLAttributes<HTMLTableElement>) {
  return (
    <div className="table-wrap card overflow-hidden">
      <table className={cn("table min-w-full text-left", className)} {...props} />
    </div>
  );
}

export function TableHead({ className, ...props }: HTMLAttributes<HTMLTableSectionElement>) {
  return <thead className={className} {...props} />;
}

export function TableBody({ className, ...props }: HTMLAttributes<HTMLTableSectionElement>) {
  return <tbody className={className} {...props} />;
}

export function Tr({ className, ...props }: HTMLAttributes<HTMLTableRowElement>) {
  return <tr className={cn("transition-colors hover:bg-white/55", className)} {...props} />;
}

export function Th({ className, ...props }: ThHTMLAttributes<HTMLTableCellElement>) {
  return (
    <th
      className={cn(
        "border-b border-primary-900/10 bg-white/40 px-4 py-3 text-left text-[11px] font-bold uppercase tracking-wider text-primary-900/80",
        className,
      )}
      {...props}
    />
  );
}

export function Td({ className, ...props }: TdHTMLAttributes<HTMLTableCellElement>) {
  return <td className={cn("border-b border-gray-900/5 px-4 py-3 text-gray-900", className)} {...props} />;
}

export function Pagination({
  page,
  pages,
  onPage,
  total,
}: {
  page: number;
  pages: number;
  onPage: (p: number) => void;
  total?: number;
}) {
  return (
    <div className="flex items-center justify-between px-1 py-3 text-sm text-gray-500">
      <div>
        {total !== undefined && <span>{total} total &middot; </span>}
        <span>
          Page {page}{pages > 0 ? ` of ${pages}` : ""}
        </span>
      </div>
      <div className="flex items-center gap-2">
        <PaginationButton onClick={() => onPage(page - 1)} disabled={page <= 1}>
          Prev
        </PaginationButton>
        {page > 1 && (
          <PaginationButton onClick={() => onPage(page - 1)}>{page - 1}</PaginationButton>
        )}
        <PaginationButton disabled className="btn-primary border-0 text-white">
          {page}
        </PaginationButton>
        {page < pages && (
          <PaginationButton onClick={() => onPage(page + 1)}>{page + 1}</PaginationButton>
        )}
        <PaginationButton onClick={() => onPage(page + 1)} disabled={page >= pages}>
          Next
        </PaginationButton>
      </div>
    </div>
  );
}

function PaginationButton({
  className,
  ...props
}: ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "btn btn-secondary btn-sm rounded-lg border border-white/80 px-3 py-1.5 text-xs disabled:cursor-not-allowed disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}
