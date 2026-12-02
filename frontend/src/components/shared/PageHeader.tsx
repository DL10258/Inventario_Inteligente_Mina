import { Tag } from '@carbon/react';

interface PageHeaderProps {
  headingId: string;
  title: string;
  subtitle: string;
  badgeText: string;
  badgeType?: 'blue' | 'cyan' | 'teal' | 'purple' | 'gray';
}

export function PageHeader({
  headingId,
  title,
  subtitle,
  badgeText,
  badgeType = 'blue',
}: PageHeaderProps) {
  return (
    <header className="page-header">
      <div className="page-header__top">
        <h1 id={headingId} tabIndex={-1} className="page-header__title">
          {title}
        </h1>
        <Tag type={badgeType} size="md">
          {badgeText}
        </Tag>
      </div>
      <p className="page-header__subtitle">{subtitle}</p>
    </header>
  );
}
