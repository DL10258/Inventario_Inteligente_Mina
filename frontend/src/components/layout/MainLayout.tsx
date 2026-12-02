import { Link, Outlet, useLocation } from 'react-router-dom';
import {
  Content,
  Header,
  HeaderContainer,
  HeaderMenuButton,
  HeaderName,
  SideNav,
  SideNavItems,
  SideNavLink,
  SkipToContent,
} from '@carbon/react';
import { Activity, Delivery } from '@carbon/icons-react';

export function MainLayout() {
  const location = useLocation();
  const isMineActive = location.pathname.startsWith('/operaciones-mina');
  const isLimaActive = location.pathname.startsWith('/logistica-lima');

  return (
    <HeaderContainer
      render={({
        isSideNavExpanded,
        onClickSideNavExpand,
      }: {
        isSideNavExpanded: boolean;
        onClickSideNavExpand: () => void;
      }) => (
        <>
          <Header aria-label="Inventario Inteligente Mina">
            <SkipToContent href="#main-content">Saltar al contenido</SkipToContent>
            <HeaderMenuButton
              aria-label={isSideNavExpanded ? 'Cerrar menú lateral' : 'Abrir menú lateral'}
              onClick={onClickSideNavExpand}
              isActive={isSideNavExpanded}
              aria-expanded={isSideNavExpanded}
            />
            <HeaderName as={Link} to="/operaciones-mina" prefix="MINERÍA">
              Inventario Predictivo Mina–Lima
            </HeaderName>

            <SideNav
              aria-label="Principal"
              expanded={isSideNavExpanded}
              onSideNavBlur={onClickSideNavExpand}
              href="#main-content"
            >
              <SideNavItems>
                <SideNavLink
                  as={Link}
                  to="/operaciones-mina"
                  renderIcon={Activity}
                  isActive={isMineActive}
                  aria-current={isMineActive ? 'page' : undefined}
                  onClick={() => {
                    if (isSideNavExpanded) onClickSideNavExpand();
                  }}
                >
                  Operaciones Mina
                </SideNavLink>
                <SideNavLink
                  as={Link}
                  to="/logistica-lima"
                  renderIcon={Delivery}
                  isActive={isLimaActive}
                  aria-current={isLimaActive ? 'page' : undefined}
                  onClick={() => {
                    if (isSideNavExpanded) onClickSideNavExpand();
                  }}
                >
                  Logística Lima
                </SideNavLink>
              </SideNavItems>
            </SideNav>
          </Header>

          <Content id="main-content" className="app-main-content">
            <Outlet />
          </Content>
        </>
      )}
    />
  );
}
